"""Règles communes (worker.py et api.py): classement des offres."""
import re

JUNK_SELLERS = re.compile(r"ali\s?express|temu|\bwish\b|shein|dhgate|banggood|alibaba|\bjoom\b|tomtop|geekbuying", re.I)
DEAL_TITLE = re.compile(r"forfait|abonnement|engagement|\bmois\b|\bsim\b|\bnso\b|d[ée]blocage|\bcoque\b|\bhousse\b|protection", re.I)


ACCESSORY = re.compile(r"\b(jeu|jeux|game|games|manette|chargeur|c[âa]ble|[ée]tui|sacoche|housse|coque|carte\s?sd|microsd|amiibo|adaptateur|dock|support|film|verre\s?tremp[ée]|sticker|skin|volant|pile|batterie|t[ée]l[ée]chargement|code)\b", re.I)
USED = re.compile(r"occasion|d['’]occasion|reconditionn|refurb|seconde main|comme neuf|[ée]tat (correct|bon|tr[èe]s bon)", re.I)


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
        if o.get("seller", "").strip().lower() in ("occasion", "neuf", "reconditionné", "reconditionne"):
            o["condition_hint"], o["seller"] = o["seller"].strip().lower(), ""
        if "condition" not in o:
            o["condition"] = condition({**o, "seller": o.get("seller", "") + " " + o.get("condition_hint", "")})
        o.pop("condition_hint", None)
        f = []
        if JUNK_SELLERS.search(o.get("seller", "")):
            f.append("marketplace-bas-de-gamme")
        if (DEAL_TITLE.search(o["title"]) or ACCESSORY.search(o["title"])) and not (DEAL_TITLE.search(q) or ACCESSORY.search(q)):
            f.append("forfait-ou-accessoire")
        if ref and o["price"] < max(5.0, ref * 0.3):
            f.append("prix-anormal")
        o["flags"] = f


# ---------------------------------------------------------------------------
# Sécurité: nettoyage des données non fiables (web, agent), fichiers privés
# ---------------------------------------------------------------------------
import json
import os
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


def write_private(f, data):
    """Écriture atomique en 0600 (le dossier d'état contient les recherches de l'utilisateur)."""
    tmp = f.with_name(f.name + f".{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(json.dumps(data, ensure_ascii=False, allow_nan=False))
    tmp.replace(f)


def web_offers_from(out, q, name="Web (Claude)", direct_key=False):
    """Normalise le fichier écrit par l'agent web (donnée non fiable) en offres propres et classées."""
    offers = []
    items = out.get("offers", []) if isinstance(out, dict) else []
    for o in (items if isinstance(items, list) else [])[:60]:
        if not isinstance(o, dict):
            continue
        try:
            price = float(o["price"])
            title = clean(o["title"], 200)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not title or not (0 < price < 100000):
            continue
        ship = o.get("shipping")
        ship = float(ship) if isinstance(ship, (int, float)) and not isinstance(ship, bool) and 0 <= ship < 10000 else None
        cond = o.get("condition") if o.get("condition") in ("neuf", "occasion", "reconditionné") else "neuf"
        offer = {"title": title, "price": price, "shipping": ship, "total": round(price + (ship or 0), 2),
                 "seller": clean(o.get("seller", ""), 80), "url": safe_url(o.get("url", "")),
                 "source": name, "condition": cond}
        if direct_key:
            offer["direct"] = o.get("direct", True) is not False
        offers.append(offer)
    flag(offers, q)
    return offers


def web_out_dir(state):
    """Dossier où l'agent web dépose son fichier. Par défaut le dossier d'état; `settings.json` {"web_out": "/chemin"}
    le déplace (agent en mode Protégé: il ne peut écrire que dans son propre dossier)."""
    cfg = read_json(state / "settings.json", {})
    p = cfg.get("web_out") if isinstance(cfg, dict) else None
    if isinstance(p, str) and p.startswith("/"):
        from pathlib import Path
        d = Path(p)
        if d.is_dir() and not d.is_symlink():
            return d
    return state


MAX_WEB_PER_DAY = 15   # plafond commun (page + suivis) de recherches web par l'agent IA payant


def web_quota_take(state):
    """Compte une recherche web dans le plafond du jour (partagé entre la page et le cron des suivis).
    Retourne False si le plafond est atteint."""
    from pathlib import Path
    f, day = Path(state) / "webquota.json", time.strftime("%Y%m%d")
    q = read_json(f, {})
    n = q.get("n", 0) if isinstance(q, dict) and q.get("day") == day and isinstance(q.get("n"), int) else 0
    if n >= MAX_WEB_PER_DAY:
        return False
    write_private(f, {"day": day, "n": n + 1})
    return True
