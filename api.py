import json
import math
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

# Python avec scrapling: PRIX_PYTHON, sinon `scrapling-python` du PATH
PY = os.environ.get("PRIX_PYTHON") or shutil.which("scrapling-python") or "/usr/local/bin/scrapling-python"
NICE = "/usr/bin/nice"
COOLDOWN = 4           # secondes minimum entre deux recherches
CACHE_SECONDS = 600    # même requête : le résultat est réutilisé
# prix_common est rechargé depuis le fichier à chaque (re)chargement de l'extension: le serveur garde sinon l'ancienne
# version en mémoire (sys.modules) après une mise à jour.
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("prix_common_fresh", Path(__file__).with_name("prix_common.py"))
_pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pc)
clean_query, read_json, write_private = _pc.clean_query, _pc.read_json, _pc.write_private
MAX_SECONDS = 240   # au-delà, une recherche « running » est déclarée en échec
MAX_PARALLEL = 1
MAX_WATCHES = 10
CONDITIONS = ("neuf", "occasion", "reconditionné", "tous")


def _dir(ctx):
    d = Path(ctx["state_dir"])
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    return d


_read = read_json
_write = write_private


def _history(ctx):
    h = _read(_dir(ctx) / "history.json", [])
    return [x for x in h if isinstance(x, dict) and "query" in x and "id" in x] if isinstance(h, list) else []


def _running(d):
    n = 0
    for f in d.glob("search-*.json"):
        r = _read(f, {})
        if r.get("status") == "running" and time.time() - r.get("started", 0) < MAX_SECONDS:
            n += 1
    return n


def _cached(ctx, d, q, force=False):
    """Identifiant d'une recherche identique de moins de 10 minutes (finie ou en cours), avec les mêmes sources.
    force (« Relancer la recherche ») : seule une recherche encore en cours est réutilisée."""
    names = [_pc.SOURCES[i] for i in _pc.enabled_sources(d)]
    for h in _history(ctx):
        if h["query"].lower() != q.lower():
            continue
        r = _read(d / f"search-{re.sub(r'[^0-9]', '', str(h['id']))}.json", {})
        age = time.time() - r.get("started", 0)
        if r.get("enabled") != names:
            continue
        if r.get("status") == "running" and age < MAX_SECONDS:
            return r.get("id")
        if (not force and r.get("status") == "done" and age < CACHE_SECONDS
                and any(s.get("ok") for s in r.get("sources", {}).values())):
            return r.get("id")
    return None


def _search(ctx, d, body):
    q = clean_query(body.get("query", ""))
    if len(q) < 2:
        return {"error": "bad_query", "message": "Requête trop courte"}
    sid = _cached(ctx, d, q, body.get("force") is True)
    if sid:
        return {"id": sid, "cached": True}
    if not shutil.which(PY):  # sans ce test, la recherche resterait « en cours » jusqu'au délai maximal
        return {"error": "scrapling_missing", "message": "Commande scrapling-python introuvable"}
    if _running(d) >= MAX_PARALLEL:
        return {"error": "busy", "message": "Une recherche est déjà en cours, patiente quelques secondes."}
    last = max((f.stat().st_mtime for f in d.glob("search-*.json")), default=0)
    if time.time() - last < COOLDOWN:
        return {"error": "cooldown", "message": "Trop de recherches rapprochées, réessaie dans quelques secondes."}
    sid = f"{int(time.time() * 1000)}{os.urandom(2).hex()}"
    sid = str(int(sid, 16))  # chiffres seuls, unique
    _write(d / f"search-{sid}.json", {"id": sid, "query": q, "status": "running", "started": time.time(),
                                       "enabled": [_pc.SOURCES[i] for i in _pc.enabled_sources(d)],
                                       "sources": {}, "offers": []})
    subprocess.Popen([NICE, "-n", "10", PY, str(Path(__file__).parent / "worker.py"), str(d), sid, q],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    hist = [h for h in _history(ctx) if h["query"].lower() != q.lower()]
    hist.insert(0, {"query": q, "id": sid, "at": time.time()})
    _write(d / "history.json", hist[:20])
    files = sorted(d.glob("search-*.json"), key=lambda f: f.stat().st_mtime)
    keep = {h["id"] for h in hist[:20]}
    for old in files[:-20]:
        if old.stem.split("-", 1)[1] not in keep:
            old.unlink(missing_ok=True)
    return {"id": sid}


def _threshold(v):
    try:
        thr = round(float(v), 2)
    except (TypeError, ValueError, OverflowError):
        return 0
    return thr if math.isfinite(thr) and thr > 0 else 0


def _watch(w):
    """Champs absents des anciens suivis : valeurs par défaut."""
    return {"condition": "neuf", "paused": False, "history": [], **w}


def _watches(d, method, body):
    f = d / "watches.json"
    ws = _pc.load_watches(f)
    if method == "POST":
        bad = {"error": "bad_watch", "message": "Produit et seuil (> 0 €) requis"}
        if body.get("delete"):
            ws = [w for w in ws if w.get("id") != str(body["delete"])]
        elif body.get("id"):  # modifier, mettre en pause, reprendre
            w = next((w for w in ws if w.get("id") == str(body["id"])), None)
            if w is None:
                return {"error": "unknown_watch", "message": "Surveillance introuvable"}
            before = (w.get("threshold"), w.get("condition", "neuf"))
            if "threshold" in body:
                if not _threshold(body["threshold"]):
                    return bad
                w["threshold"] = _threshold(body["threshold"])
            if body.get("condition") in CONDITIONS:
                w["condition"] = body["condition"]
            if "paused" in body:
                w["paused"] = body["paused"] is True
            if (w.get("threshold"), w.get("condition", "neuf")) != before:
                w["last_alert"] = None  # nouveaux critères : une alerte peut repartir
        else:
            q = clean_query(body.get("query", ""))
            thr = _threshold(body.get("threshold"))
            cond = body.get("condition") if body.get("condition") in CONDITIONS else "neuf"
            if len(q) < 2 or not thr:
                return bad
            w = next((w for w in ws if w.get("query", "").lower() == q.lower()), None)
            if w is not None:  # déjà suivi : met à jour et garde l'historique
                w.update(threshold=thr, condition=cond, paused=False, last_alert=None)
            elif len(ws) >= MAX_WATCHES:
                return {"error": "too_many", "message": "10 produits suivis au maximum"}
            else:
                ws.append(_watch({"id": f"{int(time.time())}{os.urandom(3).hex()}", "query": q, "threshold": thr,
                                  "condition": cond, "created": time.time()}))
        _write(f, ws)
    return {"watches": [_watch(w) for w in ws]}


def _settings(d, method, body):
    if method == "POST":
        want = body.get("sources")
        ids = [k for k in _pc.SOURCES if isinstance(want, list) and k in want]
        if not ids:
            return {"error": "no_source", "message": "Garde au moins une source activée"}
        cfg = _read(d / "settings.json", {})
        cfg = cfg if isinstance(cfg, dict) else {}
        cfg.pop("web_out", None)  # clé obsolète
        cfg["sources"] = ids
        _write(d / "settings.json", cfg)
    on = _pc.enabled_sources(d)
    return {"sources": [{"id": k, "name": v, "enabled": k in on} for k, v in _pc.SOURCES.items()]}


def handle(ctx, method, path, query, body):
    d = _dir(ctx)
    body = body if isinstance(body, dict) else {}
    if method == "POST" and path == "search":
        return _search(ctx, d, body)
    if method == "GET" and path == "result":
        sid = re.sub(r"\D", "", str(query.get("id", "")))
        f = d / f"search-{sid}.json"
        if not sid or not f.exists():
            return {"status": "error", "code": "gone", "error": "Recherche introuvable (supprimée ou expirée).", "offers": [], "sources": {}}
        r = _read(f, None)
        if not isinstance(r, dict):
            return {"status": "error", "code": "unreadable", "error": "Résultat illisible.", "offers": [], "sources": {}}
        if r.get("status") == "running" and time.time() - r.get("started", 0) > MAX_SECONDS:
            r["status"], r["code"], r["error"] = "error", "timeout", "La recherche a dépassé le délai maximal."
        return r
    if path == "watches":
        return _watches(d, method, body)
    if path == "settings":
        return _settings(d, method, body)
    if method == "GET" and path == "history":
        return {"history": _history(ctx)}
    return {"error": "not_found", "message": f"{method} {path}"}
