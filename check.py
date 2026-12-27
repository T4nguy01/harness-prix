#!/usr/bin/env python3
"""Vérifie les produits suivis (watches.json) et poste dans le fil de notifications quand le meilleur total
passe sous le seuil ou baisse d'au moins 5 % depuis la dernière alerte. Lancé par le cron « Prix suivis ».
Usage: check.py [--dry]   (sans IA, scrapling-python pour les sources). Les suivis en pause sont ignorés.
--dry: affiche les suivis qui seraient vérifiés ; aucune requête aux boutiques, aucune écriture, aucune alerte."""
import fcntl, os, shutil, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from prix_common import best, clean, load_watches, read_json, safe_url, write_private  # noqa: E402

STATE = Path(os.environ.get("PRIX_STATE", "/var/lib/claude-maxxing/extensions/prix"))
HERE = Path(__file__).parent
DRY = "--dry" in sys.argv


PY = os.environ.get("PRIX_PYTHON") or shutil.which("scrapling-python") or "/usr/local/bin/scrapling-python"
MAXXING, NICE = os.environ.get("PRIX_MAXXING", "/usr/local/bin/maxxing"), "/usr/bin/nice"  # PRIX_MAXXING: test uniquement
read, write = read_json, write_private


def merge(current, checked, before):
    """Reporte les résultats de la vérification sans écraser ce que l'utilisateur a changé entre-temps."""
    out = []
    for c in current:
        w = checked.get(c.get("id"))
        same = w is not None and before.get(c.get("id")) == (c.get("threshold"), c.get("condition"))
        if same:
            c = {**c, **{k: w[k] for k in ("last_check", "last_best", "history", "last_alert") if k in w}}
        out.append(c)
    return out


def main():
    f = STATE / "watches.json"
    watches = load_watches(f, move=not DRY)
    before = {w.get("id"): (w.get("threshold"), w.get("condition")) for w in watches}
    for w in watches:
        if w.get("paused"):
            print("en pause:", w["query"])
            continue
        if DRY:
            last = (w.get("last_best") or {}).get("total", "aucun")
            print(f"à vérifier: {w['query']} (seuil {float(w.get('threshold') or 0):.2f} €, dernier total relevé: {last})")
            continue
        sid = "9" + str(int(time.time() * 1000))
        out = STATE / f"search-{sid}.json"
        try:
            subprocess.run([NICE, "-n", "10", PY, str(HERE / "worker.py"), str(STATE), sid, w["query"]],
                           timeout=240, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            print("délai dépassé:", w["query"])
            continue
        res = read(out, {})
        out.unlink(missing_ok=True)
        if res.get("status") != "done":
            print("échec:", w["query"], res.get("error", ""))
            continue
        b = best(res, w)
        w["last_check"] = time.time()
        if not b:
            print("aucune offre:", w["query"])
            continue
        known = b.get("shipping") is not None
        w["last_best"] = {"total": b["total"], "seller": b.get("seller", ""), "title": b["title"], "url": b.get("url", ""),
                          "source": b["source"], "shipping_known": known}
        hist = w.setdefault("history", [])
        hist.append([int(time.time()), b["total"]])
        del hist[:-60]
        under = b["total"] <= float(w.get("threshold") or 0)
        last_alert = w.get("last_alert")
        drop = last_alert is not None and b["total"] <= last_alert * 0.95
        if (under and last_alert is None) or (under and drop):
            msg = clean(f"{w['query']} : {b['total']:.2f} € chez {b.get('seller') or b['source']} (seuil {float(w['threshold']):.0f} €)"
                        + ("" if known else " · port inconnu, total non certifié"), 300)
            print("ALERTE", msg)
            cmd = [MAXXING, "feed", "post", "--source", "prix", "--level", "success",
                   "--body=" + clean(b["title"], 300), "--dedupe", f"prix-{w['id']}-{int(b['total'])}-{time.strftime('%Y%m%d')}"]
            if safe_url(b.get("url")):
                cmd += ["--url=" + safe_url(b["url"])]
            cmd += ["--", msg]  # « -- »: un produit ou un titre commençant par « - » n'est jamais pris pour une option
            try:
                sent = subprocess.run(cmd, timeout=30, check=False).returncode == 0
            except (OSError, subprocess.SubprocessError):
                sent = False
            if sent:
                w["last_alert"] = b["total"]
            else:  # last_alert inchangé : nouvel essai au prochain passage
                print("envoi de l'alerte échoué:", w["query"])
        elif not under:
            w["last_alert"] = None  # repassé au-dessus: une nouvelle baisse sous le seuil re-déclenchera
        print("ok:", w["query"], b["total"])
    if not DRY:
        # relit le fichier : garde les suivis ajoutés, modifiés, mis en pause ou supprimés pendant la vérification
        write(f, merge(load_watches(f), {x.get("id"): x for x in watches}, before))


if DRY:  # ni dossier, ni verrou, ni écriture
    main()
else:
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = os.open(STATE / ".check.lock", os.O_WRONLY | os.O_CREAT, 0o600)  # un seul passage à la fois
    os.fchmod(lock, 0o600)  # verrou déjà créé par une ancienne version
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("déjà en cours")
        sys.exit(0)
    main()
