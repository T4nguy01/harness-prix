"""Bons plans : lecture du flux RSS public de Dealabs (stdlib seulement).
Un appel au plus toutes les 30 minutes, réponse de 1 Mo au plus, cache dans ETAT_DIR/deals.json (0600)."""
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
UA = "HarnessMeilleurPrix/0.3 (+https://github.com/T4nguy01/harness-prix)"
MAX_BODY = 1_000_000
MAX_AGE = 1800
TIMEOUT = 15
_PRICE = re.compile(r"^\s*(\d{1,3}(?:[ \u00a0\u202f.]\d{3})+|\d+)([.,]\d{1,2})?\s*€")


def _price(s):
    m = _PRICE.match(s or "")
    if not m:
        return None
    return float(re.sub(r"\D", "", m.group(1)) + (m.group(2) or "").replace(",", "."))


def _link(u):
    """Lien https sans les paramètres de suivi (ils dépassent vite la longueur acceptée)."""
    try:
        p = urlsplit((u or "").strip())
    except ValueError:
        return ""
    return _pc.safe_url(urlunsplit((p.scheme, p.netloc, p.path, "", "")))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def parse(body):
    """Octets du flux RSS -> liste d'offres. ValueError si ce n'est pas un flux acceptable."""
    if len(body) > MAX_BODY:
        raise ValueError("flux trop gros")
    text = body.decode("utf-8")
    head, sep, _ = text.partition("<rss")
    if not sep or "<!DOCTYPE" in head or "<!ENTITY" in head:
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
                    "price": price, "shop": _pc.clean(shop, 80), "image": _pc.safe_url(img)})
    return out


def _download():
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        if not r.geturl().startswith("https://"):
            raise ValueError("redirection refusée")
        return r.read(MAX_BODY + 1)  # parse() refuse ce qui dépasse


def cached(state_dir):
    """Contenu de deals.json, sans réseau ni écriture."""
    c = _pc.read_json(Path(state_dir) / "deals.json", {})
    c = c if isinstance(c, dict) else {}
    deals = c.get("deals")
    return {"tried": c.get("tried") or 0, "fetched": c.get("fetched") or 0, "error": c.get("error") or "",
            "deals": [x for x in deals if isinstance(x, dict)] if isinstance(deals, list) else []}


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
        except (OSError, ValueError, http.client.HTTPException):
            c["error"] = "unreachable"
        _pc.write_private(d / "deals.json", c)
        return c
    finally:
        os.close(lock)
