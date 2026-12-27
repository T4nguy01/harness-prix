"""Recherche de prix (lancé en processus détaché par api.py, via scrapling-python).
Usage: worker.py ETAT_DIR ID "requête". Écrit ETAT_DIR/search-ID.json (atomique)."""
import html, re, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from prix_common import SOURCES, clean_query, enabled_sources, finalize, write_private  # noqa: E402

if len(sys.argv) != 4 or not re.fullmatch(r"\d{1,40}", sys.argv[2]) or not Path(sys.argv[1]).is_dir():
    sys.exit("usage: worker.py ETAT_DIR ID requête")
state, sid, query = Path(sys.argv[1]), sys.argv[2], clean_query(sys.argv[3])
MAX_BODY = 3_000_000  # octets de page analysés au plus
WORKERS, TIMEOUT = 3, 15  # sources en parallèle, secondes par requête
out = state / f"search-{sid}.json"
res = {"id": sid, "query": query, "status": "running", "started": time.time(), "sources": {}, "offers": []}


class Blocked(RuntimeError):
    """La boutique refuse la requête : signalé tel quel, jamais contourné."""


def save():
    write_private(out, res)


def txt(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def price(s):
    m = re.search(r"((?<![\d.,])(?:\d{1,3}(?:[\s\u202f\u00a0.]\d{3})+|\d+)(?:,\d{1,2})?)\s*\u20ac", s or "")
    if not m:
        return None
    raw = re.sub(r"[\s\u202f\u00a0]", "", m.group(1))
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):  # « 1.299 » = milliers
        raw = raw.replace(".", "")
    try:
        return float(raw)
    except ValueError:
        return None



def bing_shop(Fetcher, q):
    offers = []
    for first in (0, 36):
        url = "https://www.bing.com/shop?" + urllib.parse.urlencode({"q": q, "cc": "fr", "first": first or ""})
        try:
            page = _fetch(Fetcher, url)
            body = (page.body.decode("utf-8", "ignore") if isinstance(page.body, bytes) else str(page.body))[:MAX_BODY]
            if "br-item" not in body and re.search(r"captcha|unusual traffic|robot", body, re.I):
                raise Blocked("page de blocage")
        except Exception:
            if offers:  # la deuxième page a échoué : la première reste
                break
            raise
        for it in re.split(r'<li class="br-item', body)[1:]:
            t = re.search(r'alt="([^"]+)"', it) or re.search(r'class="br-title[^"]*"[^>]*>(.*?)</', it, re.S)
            p = re.search(r'class="br-price[^"]*"[^>]*>(.*?)</', it, re.S)
            s = re.search(r'class="[^"]*\bbr-seller"[^>]*>(.*?)</div>', it, re.S)
            l = re.search(r'href="(https?://www\.bing\.com/ck/[^"]+)"', it)
            pr = price(txt(p.group(1)) if p else "")
            if not (t and pr):
                continue
            offers.append({"title": txt(t.group(1)), "price": pr, "seller": txt(s.group(1)) if s else "",
                           "url": html.unescape(l.group(1)) if l else "", "source": "Bing Shopping"})
        if not offers:  # pas de deuxième page si la première n'a rien donné
            break
    return offers


def cdiscount(Fetcher, q):
    p = _fetch(Fetcher, "https://www.cdiscount.com/search/10/" + urllib.parse.quote_plus(q) + ".html")
    offers = []
    for w in p.css('[data-e2e="offer-wrapper"]')[:30]:
        t, pr = w.css('[data-e2e="lplr-title"]'), w.css('[data-e2e="lplr-price"]')
        href = w.css("a::attr(href)").get() or ""
        if not (t and pr and price(pr[0].get_all_text())):
            continue
        full = w.get_all_text()
        link = ("https:" + href if href.startswith("//") else href).split("#")[0]
        m = re.search(r"Vendu par\s*([^\n•]+)", full)
        offers.append({"title": txt(t[0].get_all_text()), "price": price(pr[0].get_all_text()),
                       "seller": (m.group(1).strip() if m else "Cdiscount"),
                       "shipping": 0.0 if "Livraison gratuite" in full else None,
                       "url": link if link.startswith("https://") else "", "source": "Cdiscount"})
    return offers


def google_shop(Fetcher, q):
    p = _fetch(Fetcher, "https://www.google.com/search?" + urllib.parse.urlencode({"q": q, "tbm": "shop", "hl": "fr", "gl": "fr"}))
    offers = []
    for c in p.css("[data-cid]")[:40]:
        lines = [l.strip() for l in c.get_all_text().split("\n") if l.strip()]
        pi = next((i for i, l in enumerate(lines) if price(l) and "€" in l), None)
        if pi is None or pi == 0:
            continue
        seller = next((l for l in lines[pi + 1:] if not re.search(r"plus de prix|^et plus|Retours|^\(|^[\d,]+$|€", l)), "")
        offers.append({"title": lines[0], "price": price(lines[pi]), "seller": seller, "shipping": None,
                       "url": "https://www.google.com/search?" + urllib.parse.urlencode({"q": lines[0], "tbm": "shop", "hl": "fr", "gl": "fr"}),
                       "source": "Google Shopping"})
    return offers


# Lecture normale: pas d'imitation de navigateur (ni empreinte TLS, ni en-têtes « furtifs »), User-Agent qui se nomme.
UA = "Mozilla/5.0 (compatible; HarnessMeilleurPrix/0.3; +https://github.com/T4nguy01/harness-prix)"


def _get(Fetcher, url):
    return Fetcher.get(url, timeout=TIMEOUT, retries=1, impersonate=None, stealthy_headers=False, headers={"User-Agent": UA})


def _fetch(Fetcher, url):
    page = _get(Fetcher, url)
    if page.status != 200:
        raise (Blocked if page.status in (403, 429) else RuntimeError)(f"HTTP {page.status}")
    return page


def _p2(s):
    """Prix « 279€ 95 », « 19 € , 99 » ou « 247,31€ » -> float (le dernier prix du texte = prix actuel)."""
    s = re.sub(r"\s+", " ", s or "")
    m = re.findall(r"(\d[\d ]*)\s*(?:,|\.)\s*(\d{2})\s*\u20ac|(\d[\d ]*)\s*\u20ac\s*,?\s*(\d{2})\b|(\d[\d ]*)\s*\u20ac", s)
    if not m:
        return None
    a, b, c, d, e = m[-1]
    try:
        return float(f"{(a or c or e).replace(' ', '')}.{b or d or '00'}")
    except ValueError:
        return None


def _group(Fetcher, q, base, url, source):
    """LDLC et Rue du Commerce (même gabarit .pdt-item)."""
    offers = []
    for c in _fetch(Fetcher, url).css(".pdt-item")[:40]:
        t = c.css(".title-3")
        pr = c.css(".price")
        href = c.css("a::attr(href)").get() or ""
        pv = _p2(pr[0].get_all_text()) if pr else None
        nw = c.css(".new-price")
        if nw:
            pv = _p2(nw[0].get_all_text()) or pv
        if t and pv:
            offers.append({"title": txt(t[0].get_all_text()), "price": pv, "seller": source, "shipping": None,
                           "url": base + href if href.startswith("/") else href, "source": source})
    return offers


def ldlc(Fetcher, q):
    return _group(Fetcher, q, "https://www.ldlc.com", "https://www.ldlc.com/recherche/" + urllib.parse.quote(q, safe="") + "/", "LDLC")


def rueducommerce(Fetcher, q):
    return _group(Fetcher, q, "https://www.rueducommerce.fr", "https://www.rueducommerce.fr/recherche/" + urllib.parse.quote(q, safe=""), "Rue du Commerce")


def leclerc(Fetcher, q):
    offers = []
    for a in _fetch(Fetcher, "https://www.e.leclerc/recherche?q=" + urllib.parse.quote_plus(q)).css("article")[:40]:
        h3, href = a.css("h3"), a.css("a::attr(href)").get() or ""
        full = a.get_all_text()
        m = re.search(r"Vendu par\s*(.+?)\s*$", re.sub(r"\s+", " ", full))
        pv = _p2(re.sub(r"\d+\s*%", "", full))
        if h3 and pv and href:
            offers.append({"title": txt(h3[0].get_all_text()), "price": pv,
                           "seller": (m.group(1)[:60] if m else "E.Leclerc"), "shipping": None,
                           "url": "https://www.e.leclerc" + href if href.startswith("/") else href, "source": "E.Leclerc"})
    return offers


def boulanger(Fetcher, q):
    offers = []
    for a in _fetch(Fetcher, "https://www.boulanger.com/resultats?tr=" + urllib.parse.quote_plus(q)).css("article.product-list__product")[:40]:
        pe = a.css("[data-product-price]")
        link = a.css('a[href*="/ref/"]')
        if not (pe and link):
            continue
        try:
            pv = float(pe[0].attrib["data-product-price"])
        except (KeyError, ValueError):
            continue
        title = re.sub(r"\s+", " ", txt(link[0].get_all_text()))
        offers.append({"title": title, "price": pv, "seller": "Boulanger", "shipping": None,
                       "url": "https://www.boulanger.com" + link[0].attrib.get("href", ""), "source": "Boulanger"})
    return offers


FETCHERS = {"bing": bing_shop, "cdiscount": cdiscount, "google": google_shop, "ldlc": ldlc,
            "rueducommerce": rueducommerce, "leclerc": leclerc, "boulanger": boulanger}


def source_result(future):
    """(état de la source, offres) : « ok », « empty » (réponse sans offre), « blocked » (refus, page de blocage) ou « failed »."""
    try:
        got = future.result()
    except Exception as e:  # une source en panne ne bloque pas les autres
        state_ = "blocked" if isinstance(e, Blocked) else "failed"
        return {"ok": False, "state": state_, "count": 0, "error": str(e)[:200]}, []
    if not got:
        return {"ok": False, "state": "empty", "count": 0}, []
    return {"ok": True, "state": "ok", "count": len(got)}, got[:80]


def run():
    from scrapling.fetchers import Fetcher
    ids = enabled_sources(state)
    res["enabled"] = [SOURCES[i] for i in ids]
    save()
    raw = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        jobs = {pool.submit(FETCHERS[i], Fetcher, query): SOURCES[i] for i in ids}
        for job in as_completed(jobs):  # seul ce fil écrit le fichier, à chaque source terminée
            res["sources"][jobs[job]], got = source_result(job)
            raw += got
            res["offers"] = finalize(raw, query)
            save()
    res["status"] = "done"
    res["finished"] = time.time()
    save()
    for f in state.glob("search-*.tmp"):  # restes d'un worker tué
        if time.time() - f.stat().st_mtime > 600:
            f.unlink(missing_ok=True)


try:
    run()
except ImportError:  # Scrapling absent de scrapling-python : message clair pour la page
    res["status"], res["error"] = "error", "scrapling_missing"
    save()
except Exception as e:
    res["status"], res["error"] = "error", str(e)[:300]
    save()
