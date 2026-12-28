#!/usr/bin/env python3
"""Alertes par mot-clé : poste dans le fil de notifications chaque offre du flux Dealabs qui contient le mot-clé
sous le prix maximum, une seule fois par offre. Sans IA. Les alertes en pause sont ignorées.
Usage: check.py --deals [--dry]
Sans --deals (ancien suivi de prix toutes les 6 heures) : ne fait rien, aucune requête, aucune écriture.
--dry: affiche ce qui serait fait ; aucune requête réseau, aucune écriture, aucune alerte."""
import fcntl, hashlib, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from prix_common import clean, load_watches, matching_deals, safe_url, watches_lock, write_private  # noqa: E402
from deals import MAX_AGE, fetch_deals  # noqa: E402

STATE = Path(os.environ.get("PRIX_STATE", "/var/lib/claude-maxxing/extensions/prix"))
DRY = "--dry" in sys.argv
MAXXING = os.environ.get("PRIX_MAXXING", "/usr/local/bin/maxxing")  # PRIX_MAXXING: test uniquement
MAX_DEAL_ALERTS = 5  # par alerte et par passage ; le reste part au passage suivant


def merge(current, checked, before):
    """Reporte les résultats de la vérification sans écraser ce que l'utilisateur a changé entre-temps."""
    out = []
    for c in current:
        w = checked.get(c.get("id"))
        if w is not None and before.get(c.get("id")) == c.get("threshold"):
            c = {**c, **{k: w[k] for k in ("last_check", "last_best", "seen") if k in w}}
            if "last_best" not in w:
                c.pop("last_best", None)
        out.append(c)
    return out


def post(msg, body, url, dedupe):
    cmd = [MAXXING, "feed", "post", "--source", "prix", "--level", "success", "--body=" + clean(body, 300), "--dedupe", dedupe]
    if safe_url(url):
        cmd += ["--url=" + safe_url(url)]
    cmd += ["--", msg]  # « -- »: un produit ou un titre commençant par « - » n'est jamais pris pour une option
    try:
        return subprocess.run(cmd, timeout=30, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def check_deals(w, feed, seen):
    """Alerte une fois par offre (dédoublonnage par lien, toutes alertes confondues)."""
    top = float(w.get("threshold") or 0)
    found = [x for x in matching_deals(feed, w["query"]) if x.get("price") is not None and x["price"] <= top]
    w["last_check"] = time.time()
    if found:
        x = found[0]  # la moins chère
        w["last_best"] = {"total": x["price"], "seller": x.get("shop", ""), "title": x["title"], "url": x["link"],
                          "source": "Dealabs"}
    else:
        w.pop("last_best", None)
    sent = 0
    for x in found:
        link = x["link"]
        if link in seen or sent >= MAX_DEAL_ALERTS:
            continue
        price = f"{x['price']:.2f}".replace(".", ",")
        msg = clean(f"Bon plan « {w['query']} » : {price} €" + (f" chez {x['shop']}" if x.get("shop") else "")
                    + " (source : Dealabs)", 300)
        print("ALERTE", msg)
        if not post(msg, x["title"], link, "prix-deal-" + hashlib.sha1(link.encode()).hexdigest()[:16]):
            print("envoi de l'alerte échoué:", w["query"])
            continue
        sent += 1
        seen.add(link)
        w["seen"] = (w.get("seen", []) + [link])[-200:]
    print("ok:", w["query"], f"({len(found)} offre(s) correspondante(s))")


def main():
    f = STATE / "watches.json"
    if DRY:
        watches = load_watches(f, move=False)
    else:
        with watches_lock(f):
            watches = load_watches(f)
    watches = [w for w in watches if w.get("kind") == "deal"]
    feed = None
    if DRY:
        print("à collecter: flux Dealabs")
    else:
        # 1 minute de marge : sinon un passage lancé 30 minutes après le précédent retombe sur le cache
        feed = fetch_deals(STATE, max_age=MAX_AGE - 60)
        print(f"flux Dealabs: {len(feed['deals'])} offre(s)" + (" (dernière lecture en échec)" if feed["error"] else ""))
    before = {w.get("id"): w.get("threshold") for w in watches}
    seen = {u for w in watches for u in w.get("seen", [])}
    for w in watches:
        if w.get("paused"):
            print("en pause:", w["query"])
        elif DRY:
            print(f"à vérifier (bon plan): {w['query']} (prix maximum {float(w.get('threshold') or 0):.2f} €)")
        elif not feed["deals"]:
            print("échec:", w["query"], "flux Dealabs indisponible")
        else:
            check_deals(w, feed["deals"], seen)
    if not DRY and watches:
        # relit le fichier : garde les alertes ajoutées, modifiées, mises en pause ou supprimées pendant la vérification
        with watches_lock(f):
            write_private(f, merge(load_watches(f), {x.get("id"): x for x in watches}, before))


if "--deals" not in sys.argv:  # ancien suivi de prix : rien à lire, rien à écrire
    print("aucune boutique lue, suivi de prix désactivé")
elif DRY:  # ni dossier, ni verrou, ni écriture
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
