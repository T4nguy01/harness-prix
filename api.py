import math
import os
import time
from pathlib import Path

# prix_common est rechargé depuis le fichier à chaque (re)chargement de l'extension: le serveur garde sinon l'ancienne
# version en mémoire (sys.modules) après une mise à jour.
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("prix_common_fresh", Path(__file__).with_name("prix_common.py"))
_pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pc)
_dspec = importlib.util.spec_from_file_location("prix_deals_fresh", Path(__file__).with_name("deals.py"))
_deals_mod = importlib.util.module_from_spec(_dspec)
_dspec.loader.exec_module(_deals_mod)
MAX_WATCHES = 10   # alertes par mot-clé
SORTS = ("date", "price", "price_desc")


def _dir(ctx):
    d = Path(ctx["state_dir"])
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    return d


def _threshold(v):
    try:
        thr = round(float(v), 2)
    except (TypeError, ValueError, OverflowError):
        return 0
    return thr if math.isfinite(thr) and thr > 0 else 0


def _watch(w):
    """Champs absents des anciens suivis : valeurs par défaut (sans « kind » : ancien suivi de prix)."""
    return {"kind": "price", "paused": False, **w}


def _watches(d, method, body):
    """Alertes par mot-clé (kind=deal). Les anciens suivis de prix restent listés et peuvent seulement être supprimés."""
    f = d / "watches.json"
    with _pc.watches_lock(f):  # lire, modifier, écrire sans écriture concurrente
        return _update_watches(f, method, body)


def _update_watches(f, method, body):
    ws = _pc.load_watches(f)
    if method == "POST":
        bad = {"error": "bad_watch", "message": "Mot-clé et prix maximum (> 0 €) requis"}
        gone = {"error": "price_unavailable", "message": "Suivi de prix indisponible : aucune boutique n'est lue"}
        if body.get("delete"):
            ws = [w for w in ws if w.get("id") != str(body["delete"])]
        elif body.get("id"):  # modifier, mettre en pause, reprendre
            w = next((w for w in ws if w.get("id") == str(body["id"])), None)
            if w is None:
                return {"error": "unknown_watch", "message": "Alerte introuvable"}
            if w.get("kind") != "deal":
                return gone
            if "threshold" in body:
                thr = _threshold(body["threshold"])
                if not thr:
                    return bad
                if thr != w.get("threshold"):
                    w["threshold"] = thr
                    w.pop("last_best", None)
            if "paused" in body:
                w["paused"] = body["paused"] is True
        else:
            if body.get("kind", "deal") != "deal":
                return gone
            q = _pc.clean_query(body.get("query", ""))
            thr = _threshold(body.get("threshold"))
            if len(q) < 2 or not thr:
                return bad
            deals = [w for w in ws if w.get("kind") == "deal"]
            w = next((w for w in deals if w.get("query", "").lower() == q.lower()), None)
            if w is not None:  # déjà suivi : met à jour, les offres déjà annoncées restent connues
                if thr != w.get("threshold"):
                    w.pop("last_best", None)
                w.update(threshold=thr, paused=False)
            elif len(deals) >= MAX_WATCHES:
                return {"error": "too_many", "message": "10 alertes au maximum"}
            else:
                ws.append(_watch({"id": f"{int(time.time())}{os.urandom(3).hex()}", "kind": "deal", "query": q,
                                  "threshold": thr, "created": time.time()}))
        _pc.write_private(f, ws)
    return {"watches": [_watch(w) for w in ws]}


def _deals(d, query):
    """Offres du flux, cherchées, filtrées et triées. Le flux est relu au plus toutes les 30 minutes."""
    data = _deals_mod.fetch_deals(d)
    items = data["deals"]
    q = _pc.clean_query(query.get("q", ""))
    shop, cat = _pc.clean(query.get("shop", ""), 80), _pc.clean(query.get("category", ""), 60)
    top = _threshold(query.get("max_price"))
    hours = _threshold(query.get("hours"))
    since = time.time() - hours * 3600 if hours else 0
    found = _pc.matching_deals(items, q) if q else items
    out = [x for x in found if (not shop or x.get("shop") == shop) and (not cat or x.get("category") == cat)
           and (not top or (x.get("price") is not None and x["price"] <= top))
           and (not since or (x.get("date") or 0) >= since)]
    sort = query.get("sort") if query.get("sort") in SORTS else "date"
    if sort == "date":
        out.sort(key=lambda x: x.get("date") or 0, reverse=True)
    else:  # prix inconnu en dernier dans les deux sens
        sign = -1 if sort == "price_desc" else 1
        out.sort(key=lambda x: (x.get("price") is None, sign * (x.get("price") or 0)))
    return {"deals": out, "total": len(items), "fetched": data["fetched"], "error": data["error"],
            "shops": sorted({x["shop"] for x in items if x.get("shop")}, key=str.lower),
            "categories": sorted({x["category"] for x in items if x.get("category")}, key=str.lower),
            "source": {"name": "Dealabs", "url": "https://www.dealabs.com"}}


def _product(d, query):
    """Fiche produit : offres Dealabs en cours, prix enregistrés des bons plans Dealabs et liens de recherche
    par boutique (construits ici, ouverts par le navigateur ; aucune boutique n'est lue)."""
    q = _pc.clean_query(query.get("q", ""))
    if len(q) < 2:
        return {"error": "bad_query", "message": "Requête trop courte"}
    data = _deals_mod.fetch_deals(d)
    history = sorted(_pc.matching_deals(_deals_mod.history(d), q), key=lambda x: x.get("at") or 0, reverse=True)
    priced = [x for x in history if x.get("price") is not None]
    low = min(priced, key=lambda x: x["price"], default=None)
    return {"query": q, "deals": _pc.matching_deals(data["deals"], q), "error": data["error"],
            "history": priced[:100], "count": len(priced), "low": low,
            "first_at": priced[-1]["at"] if priced else None, "shops": _pc.search_links(q)}


def handle(ctx, method, path, query, body):
    d = _dir(ctx)
    body = body if isinstance(body, dict) else {}
    if method == "GET" and path == "deals":
        return _deals(d, query or {})
    if method == "GET" and path == "product":
        return _product(d, query or {})
    if path == "watches":
        return _watches(d, method, body)
    return {"error": "not_found", "message": f"{method} {path}"}
