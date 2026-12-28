"""Règles communes (api.py, check.py, deals.py) : nettoyage des données, fichiers privés, recherche dans les
bons plans et liens de recherche par boutique. Aucune boutique n'est jamais lue."""
import json
import os
import re
import sys
import time
import unicodedata
from urllib.parse import quote, urlsplit

# ---------------------------------------------------------------------------
# Sécurité: nettoyage des données non fiables (web), fichiers privés
# ---------------------------------------------------------------------------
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


def words(q):
    return [re.compile(r"(^|[^a-z0-9à-ÿ])" + re.escape(w) + r"([^a-z0-9à-ÿ]|$)", re.I) for w in q.lower().split() if w]


def fold(s):
    """Minuscules sans accents."""
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "")) if not unicodedata.combining(c)).casefold().replace("’", "'")


def matching_deals(deals, q):
    """Offres du flux dont le titre contient tous les mots de la recherche (sans casse ni accents),
    avec titre et lien. La moins chère d'abord, prix inconnu en dernier."""
    rx = words(fold(q))
    out = [x for x in deals if rx and x.get("title") and safe_url(x.get("link"))
           and all(r.search(fold(x["title"])) for r in rx)]
    return sorted(out, key=lambda x: (x.get("price") is None, x.get("price") or 0))

# ---------------------------------------------------------------------------
# Boutiques : liens de recherche ouverts par le navigateur de l'utilisateur, jamais lus par le serveur
# ---------------------------------------------------------------------------
# Liste arrêtée le 28/12/2026 : robots.txt et conditions lus, aucun des deux n'interdit la page de recherche.
SHOPS = (("Amazon", "https://www.amazon.fr/s?k="),
         ("Alternate", "https://www.alternate.fr/listing.xhtml?q="))


def search_links(q):
    """Adresse de recherche de chaque boutique ; le terme est entièrement encodé."""
    return [{"name": name, "url": base + quote(q, safe="")} for name, base in SHOPS]
