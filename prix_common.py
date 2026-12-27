"""Règles communes (worker.py et api.py): classement des offres."""
import re

JUNK_SELLERS = re.compile(r"ali\s?express|temu|\bwish\b|shein|dhgate|banggood|alibaba|\bjoom\b|tomtop|geekbuying", re.I)
DEAL_TITLE = re.compile(r"forfait|abonnement|engagement|\bmois\b|\bsim\b|\bnso\b|d[ée]blocage|\bcoque\b|\bhousse\b|protection", re.I)


ACCESSORY = re.compile(r"\b(jeu|jeux|game|games|manette|chargeur|c[âa]ble|[ée]tui|sacoche|housse|coque|carte\s?sd|microsd|amiibo|adaptateur|dock|support|film|verre\s?tremp[ée]|sticker|skin|volant|pile|batterie|t[ée]l[ée]chargement|code)\b", re.I)
USED = re.compile(r"occasion|d['’]occasion|reconditionn|refurb|seconde main|comme neuf|[ée]tat (correct|bon|tr[èe]s bon)", re.I)


# un « vendeur » qui n'est qu'un état du produit n'est pas un vendeur
STATE_SELLER = re.compile(r"^(d['’]\s?)?(occasion|neuf|reconditionn[ée]?)e?s?$", re.I)
LOT = re.compile(r"\blots?\s+(de\b|\d)|\bpack\s+de\s+\d", re.I)


def condition(o):
    s = (o.get("seller", "") + " " + o["title"])
    if re.search(r"reconditionn|refurb", s, re.I):
        return "reconditionné"
    if re.search(r"occasion|seconde main|comme neuf|\bused\b", s, re.I):
        return "occasion"
    return "neuf"


def flag(offers, q):
    """Marque (sans supprimer) ce qui ressemble à de la pub, un accessoire ou un prix trompeur."""
    words = [w for w in q.lower().split() if w]
    rel = sorted(o["price"] for o in offers if all(w in o["title"].lower() for w in words)) or sorted(o["price"] for o in offers)
    ref = rel[int(len(rel) * 0.75)] if rel else 0  # le produit principal est plutôt dans le haut de la fourchette
    for o in offers:
        if STATE_SELLER.match(o.get("seller", "").strip()):
            o["condition_hint"], o["seller"] = o["seller"].strip().lower(), ""
        if "condition" not in o:
            o["condition"] = condition({**o, "seller": o.get("seller", "") + " " + o.get("condition_hint", "")})
        o.pop("condition_hint", None)
        f = []
        if JUNK_SELLERS.search(o.get("seller", "")):
            f.append("marketplace-bas-de-gamme")
        if (DEAL_TITLE.search(o["title"]) or ACCESSORY.search(o["title"])) and not (DEAL_TITLE.search(q) or ACCESSORY.search(q)):
            f.append("forfait-ou-accessoire")
        if LOT.search(o["title"]) and not LOT.search(q):
            f.append("lot")
        if ref and o["price"] < max(5.0, ref * 0.3):
            f.append("prix-anormal")
        o["flags"] = f


# ---------------------------------------------------------------------------
# Sécurité: nettoyage des données non fiables (web), fichiers privés
# ---------------------------------------------------------------------------
import json
import os
import sys
import time
from urllib.parse import urlsplit

MAX_JSON = 3_000_000  # octets: un fichier d'état plus gros est ignoré (anti-saturation mémoire)
_INVISIBLE = re.compile(r"[\x00-\x1f\x7f-\x9f​-‏‪-‮⁦-⁩﻿]+")
_QUERY_BAD = re.compile(r"[^\w\s\-+.,'’/&()#%:\"×]", re.U)


def clean(s, n=200):
    """Texte venant du web: sans caractères de contrôle ni bidi/invisibles, espaces réduits, tronqué."""
    return re.sub(r"\s+", " ", _INVISIBLE.sub(" ", str(s if s is not None else ""))).strip()[:n]


def clean_query(q, n=120):
    """Requête utilisateur: lettres, chiffres et ponctuation courante seulement (pas de ` $ \\ < > ; | { })."""
    return re.sub(r"\s+", " ", _QUERY_BAD.sub(" ", clean(q, 400))).strip()[:n]


def safe_url(u):
    """URL https vers un nom de domaine public: sinon chaîne vide (pas d'identifiants, d'IP, de localhost)."""
    u = str(u or "").strip()
    if not u.startswith("https://") or len(u) > 500 or re.search(r"[\s\x00-\x1f\x7f<>\"'`\\]", u):
        return ""
    try:
        p = urlsplit(u)
        host = (p.hostname or "").lower()
        port = p.port
    except ValueError:
        return ""
    if p.username or p.password or port not in (None, 443) or "." not in host:
        return ""
    if re.fullmatch(r"[\d.]+|[0-9a-f:]+", host) or host.endswith((".local", ".internal", ".lan", ".localhost")):
        return ""
    return u


def read_json(f, default):
    """Lit un JSON d'état; défaut si absent, illisible, trop gros ou lien symbolique."""
    try:
        if f.is_symlink() or f.stat().st_size > MAX_JSON:
            return default
        return json.loads(f.read_text())
    except (OSError, ValueError, RecursionError):
        return default


def load_watches(f, move=True):
    """Suivis de watches.json. Fichier illisible ou mal formé : mis de côté (jamais écrasé) et liste vide.
    move=False (--dry) : le fichier reste en place."""
    if not f.exists() and not f.is_symlink():
        return []
    ws = read_json(f, None)
    if isinstance(ws, list) and all(isinstance(w, dict) and isinstance(w.get("id"), str) and isinstance(w.get("query"), str)
                                    and isinstance(w.get("threshold", 0), (int, float)) for w in ws):
        return ws
    if move:
        aside = base = f.with_name(f"{f.name}.corrompu-{time.strftime('%Y%m%d')}")
        n = 1
        while aside.exists() or aside.is_symlink():  # ne pas écraser une mise de côté du même jour
            n += 1
            aside = base.with_name(f"{base.name}-{n}")
        try:
            f.rename(aside)
        except FileNotFoundError:  # déjà mis de côté par un autre processus
            return []
    print(f"{f.name} illisible" + (f", mis de côté : {aside.name}" if move else ""), file=sys.stderr)
    return []


def write_private(f, data):
    """Écriture atomique en 0600 (le dossier d'état contient les recherches de l'utilisateur)."""
    tmp = f.with_name(f.name + f".{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(json.dumps(data, ensure_ascii=False, allow_nan=False))
    tmp.replace(f)


# ---------------------------------------------------------------------------
# Sources, réglages, mise en forme des résultats
# ---------------------------------------------------------------------------
SOURCES = {"ldlc": "LDLC"}
# Sources écartées le 28/12/2026 (robots.txt, accès). Le code de lecture reste dans worker.py : pour en
# réactiver une, déplacer sa ligne dans SOURCES après avoir revérifié les conditions du site.
EXCLUDED = {
    "rueducommerce": ("Rue du Commerce", "robots.txt interdit /recherche/"),
    "cdiscount": ("Cdiscount", "accès bloqué (robots.txt en erreur 403)"),
    "boulanger": ("Boulanger", "accès bloqué (erreur 400)"),
    "leclerc": ("E.Leclerc", "non retenu par défaut (résultats irréguliers, pas de robots.txt)"),
    "bing": ("Bing Shopping", "moteur de recherche, requêtes automatisées non retenues"),
    "google": ("Google Shopping", "moteur de recherche, requêtes automatisées non retenues"),
}


def enabled_sources(state):
    """Identifiants des sources activées (settings.json, clé « sources »). Absente, vide ou invalide : toutes les actives."""
    cfg = read_json(state / "settings.json", {})
    want = cfg.get("sources") if isinstance(cfg, dict) else None
    got = [k for k in SOURCES if isinstance(want, list) and k in want]
    return got or list(SOURCES)


def finalize(raw, q):
    """Offres brutes des sources -> offres nettoyées, doublons regroupés, total, marquées et classées.
    Le total est « prix + port connu » : un port inconnu reste inconnu (shipping None), il n'est pas gratuit."""
    seen, uniq = {}, []
    for r in raw:
        o = dict(r)
        o["title"], o["seller"], o["url"] = clean(o.get("title"), 200), clean(o.get("seller"), 80), safe_url(o.get("url"))
        if not o["title"] or not (0 < o["price"] < 100000):
            continue
        o.setdefault("shipping", None)
        k = (o["title"].lower(), o["price"], o["seller"].lower())
        i = seen.get(k)
        if i is None:
            seen[k] = len(uniq)
            uniq.append(o)
            o["duplicates"] = 0
            continue
        kept = uniq[i]
        n = kept["duplicates"] + 1
        if kept["shipping"] is None and o["shipping"] is not None:  # garde l'offre qui donne le port
            uniq[i] = kept = o
        elif not kept["url"]:
            kept["url"] = o["url"]
        kept["duplicates"] = n
    for o in uniq:
        o["total"] = round(o["price"] + (o["shipping"] if o["shipping"] is not None else 0), 2)
    flag(uniq, q)
    return sorted(uniq, key=lambda o: (o["total"], o["shipping"] is None))


def words(q):
    return [re.compile(r"(^|[^a-z0-9à-ÿ])" + re.escape(w) + r"([^a-z0-9à-ÿ]|$)", re.I) for w in q.lower().split() if w]


def best(res, w):
    """Meilleure offre à port connu. Une offre à port inconnu (prix hors port) n'est retenue que s'il n'y en a
    aucune à port connu, ou si elle seule passe sous le seuil : elle est alors annoncée comme non certifiée."""
    rx = words(w["query"])
    cond = w.get("condition", "neuf")
    ok = [o for o in res.get("offers", []) if not o.get("flags") and all(r.search(o["title"]) for r in rx)
          and (cond == "tous" or o.get("condition", "neuf") == cond)]
    if not ok:
        return None
    low = min(ok, key=lambda o: o["total"])
    sure = min((o for o in ok if o.get("shipping") is not None), key=lambda o: o["total"], default=None)
    thr = float(w.get("threshold") or 0)
    if sure and (sure["total"] <= thr or low["total"] > thr):
        return sure
    return low
