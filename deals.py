"""Bons plans : lecture du flux RSS public de Dealabs (stdlib seulement).
Un appel au plus toutes les 30 minutes, réponse de 1 Mo au plus, cache dans ETAT_DIR/deals.json (0600).
Prix déjà vus dans le flux : ETAT_DIR/deals-history.json (0600). C'est la seule lecture faite par le serveur."""
import fcntl
import html
import http.client
import importlib.util
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

# prix_common chargé depuis son fichier : le serveur garde sinon l'ancienne version après une mise à jour
_spec = importlib.util.spec_from_file_location("prix_common_deals", Path(__file__).with_name("prix_common.py"))
_pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pc)

FEED_URL = "https://www.dealabs.com/rss/tous"
UA = "HarnessMeilleurPrix/0.4 (+https://github.com/T4nguy01/harness-prix)"
MAX_BODY = 1_000_000
MAX_AGE = 1800
TIMEOUT = 15
MAX_HISTORY = 2000
_PRICE = re.compile(r"^\s*(\d{1,3}(?:[ \u00a0\u202f.]\d{3})+|\d+)([.,]\d{1,2})?\s*€")


def _price(s):
    m = _PRICE.match(s or "")
    if not m:
        return None
    return float(re.sub(r"\D", "", m.group(1)) + (m.group(2) or "").replace(",", "."))


def _dealabs(u):
    """URL https sûre sur dealabs.com ou un de ses sous-domaines, sinon chaîne vide."""
    u = _pc.safe_url(u)
    host = urlsplit(u).hostname if u else ""
    return u if host == "dealabs.com" or (host or "").endswith(".dealabs.com") else ""


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _dealabs(newurl):
            raise ValueError("redirection refusée")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _link(u):
    """Lien https sans les paramètres de suivi (ils dépassent vite la longueur acceptée)."""
    try:
        p = urlsplit((u or "").strip())
    except ValueError:
        return ""
    return _dealabs(urlunsplit((p.scheme, p.netloc, p.path, "", "")))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def parse(body):
    """Octets du flux RSS -> liste d'offres. ValueError si ce n'est pas un flux acceptable."""
    if len(body) > MAX_BODY:
        raise ValueError("flux trop gros")
    text = body.decode("utf-8")
    if "<rss" not in text or "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("flux refusé")
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        raise ValueError("XML illisible") from e
    out = []
    for item in root.iter("item"):
        kids = {}
        for c in item:
            kids.setdefault(_local(c.tag), c)
        txt = lambda k: (kids[k].text or "") if k in kids else ""  # noqa: E731
        attr = lambda k, a: kids[k].get(a, "") if k in kids else ""  # noqa: E731
        title, link = _pc.clean(html.unescape(txt("title")), 200), _link(txt("link"))
        if not title or not link:
            continue
        desc = txt("description")
        m = re.match(r"\s*<strong>(.*?)</strong>", desc, re.S)
        lead = html.unescape(m.group(1)) if m else ""
        price = _price(lead)
        shop = lead.split(" - ", 1)[1] if price is not None and " - " in lead else attr("merchant", "name")
        if price is None:
            price = _price(attr("merchant", "price"))
        img = attr("content", "url") or attr("thumbnail", "url")
        if not img:
            i = re.search(r'<img[^>]+src="([^"]+)"', desc)
            img = html.unescape(i.group(1)) if i else ""
        try:
            date = parsedate_to_datetime(txt("pubDate")).timestamp()
        except (TypeError, ValueError, OverflowError):
            date = None
        out.append({"title": title, "link": link, "date": date, "category": _pc.clean(txt("category"), 60),
                    "price": price, "shop": _pc.clean(shop, 80), "image": _dealabs(img)})
    return out


def _download():
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": UA})
    with urllib.request.build_opener(_Redirect).open(req, timeout=TIMEOUT) as r:
        return r.read(MAX_BODY + 1)  # parse() refuse ce qui dépasse


def cached(state_dir):
    """Contenu de deals.json, sans réseau ni écriture."""
    c = _pc.read_json(Path(state_dir) / "deals.json", {})
    c = c if isinstance(c, dict) else {}
    deals = c.get("deals")
    return {"tried": c.get("tried") or 0, "fetched": c.get("fetched") or 0, "error": c.get("error") or "",
            "deals": [x for x in deals if isinstance(x, dict)] if isinstance(deals, list) else []}


def history(state_dir):
    """Prix enregistrés des bons plans : [{at, title, link, price, shop}], du plus ancien au plus récent."""
    h = _pc.read_json(Path(state_dir) / "deals-history.json", [])
    return [x for x in h if isinstance(x, dict) and isinstance(x.get("at"), (int, float))
            and isinstance(x.get("price"), (int, float))] if isinstance(h, list) else []


def _record(state_dir, got, at):
    """Ajoute les couples (lien, prix) pas encore enregistrés."""
    old = history(state_dir)
    known = {(x.get("link"), x["price"]) for x in old}
    new = [{"at": int(at), "title": x["title"], "link": x["link"], "price": x["price"], "shop": x["shop"]}
           for x in got if x["price"] is not None and (x["link"], x["price"]) not in known]
    if new:
        _pc.write_private(Path(state_dir) / "deals-history.json", (old + new)[-MAX_HISTORY:])


def fetch_deals(state_dir, max_age=MAX_AGE):
    """Offres du flux, depuis le cache s'il a moins de max_age secondes. Un échec compte comme un appel :
    on garde les anciennes offres et on ne réessaie qu'après le même délai."""
    d = Path(state_dir)
    lock = os.open(d / ".deals.lock", os.O_WRONLY | os.O_CREAT, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        c = cached(d)
        if 0 <= time.time() - c["tried"] < max_age:
            return c
        c["tried"] = time.time()
        _pc.write_private(d / "deals.json", c)  # noté avant l'appel, même si le processus est tué
        try:
            got = parse(_download())
            if not got:
                raise ValueError("flux vide")
            c.update(deals=got, fetched=time.time(), error="")
            _record(d, got, c["fetched"])
        except (OSError, ValueError, http.client.HTTPException):
            c["error"] = "unreachable"
        _pc.write_private(d / "deals.json", c)
        return c
    finally:
        os.close(lock)
