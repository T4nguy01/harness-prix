"""Règles communes (api.py, check.py, deals.py) : nettoyage des données, fichiers privés, recherche dans les
bons plans et liens de recherche par boutique. Aucune boutique n'est jamais lue."""
import fcntl
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
from contextlib import contextmanager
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
    """Écriture atomique en 0600 (le dossier d'état contient les recherches de l'utilisateur) :
    fichier temporaire unique (mkstemp le crée en 0600) puis os.replace."""
    fd, tmp = tempfile.mkstemp(prefix=f.name + ".", suffix=".tmp", dir=f.parent)
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(json.dumps(data, ensure_ascii=False, allow_nan=False))
        os.replace(tmp, f)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextmanager
def watches_lock(f):
    """Verrou exclusif autour de « lire, modifier, écrire » watches.json (page et tâche planifiée)."""
    fd = os.open(f.with_name(".watches.lock"), os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def fold(s):
    """Minuscules sans accents."""
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "")) if not unicodedata.combining(c)).casefold().replace("’", "'")


def _pattern(word):
    """Mot de la recherche : un espace est toléré entre des lettres et un chiffre (« switch2 » = « switch 2 »)."""
    return r"\s*".join(map(re.escape, re.split(r"(?<=[a-z])(?=\d)", word)))


def _whole(pattern):
    """Le motif doit être un mot entier : « switch 2 » ne trouve pas « Switch 20 »."""
    return re.compile(r"(?<![^\W_])" + pattern + r"(?![^\W_])")


def terms(q):
    """Une fonction de test par condition, à appliquer au titre passé par fold().
    Mot suivi d'un nombre seul (pas « 4k » ni « 128go ») : les deux se suivent, collés ou non (« switch 2 » trouve « Switch2 », pas « Switch 20 »).
    Un nombre d'au moins deux chiffres peut aussi être ailleurs dans le titre (« samsung 55 »),
    sauf si le mot y est suivi d'un autre nombre."""
    ws = fold(q).split()
    out, i = [], 0
    while i < len(ws):
        if i + 1 < len(ws) and re.search(r"[a-z]$", ws[i]) and re.fullmatch(r"\d+", ws[i + 1]):
            a, b = _pattern(ws[i]), _pattern(ws[i + 1])
            joined, word, num = _whole(a + r"\s*" + b), _whole(a), _whole(b)
            other = _whole(a + r"\s*\d+")
            loose = re.match(r"\d\d", ws[i + 1])
            out.append(lambda t, j=joined, w=word, n=num, o=other, l=loose:
                       bool(j.search(t) or (l and w.search(t) and n.search(t) and not o.search(t))))
            i += 2
        else:
            out.append(lambda t, r=_whole(_pattern(ws[i])): bool(r.search(t)))
            i += 1
    return out


def matching_deals(deals, q):
    """Offres du flux dont le titre contient tous les mots de la recherche (sans casse ni accents),
    avec titre et lien. La moins chère d'abord, prix inconnu en dernier."""
    wanted = terms(q)

    def found(title):
        t = fold(title)
        return all(test(t) for test in wanted)

    out = [x for x in deals if wanted and x.get("title") and safe_url(x.get("link")) and found(x["title"])]
    return sorted(out, key=lambda x: (x.get("price") is None, x.get("price") or 0))

# ---------------------------------------------------------------------------
# Boutiques : liens de recherche ouverts par le navigateur de l'utilisateur, jamais lus par le serveur
# ---------------------------------------------------------------------------
# {} = terme cherché, entièrement encodé. Formats vérifiés ou non au 28/12/2026 : voir le fichier README.
SHOPS = (("Amazon", "https://www.amazon.fr/s?k={}"),
         ("Fnac", "https://www.fnac.com/SearchResult/ResultList.aspx?Search={}"),
         ("Darty", "https://www.darty.com/nav/recherche?text={}"),
         ("Cdiscount", "https://www.cdiscount.com/search/10/{}.html"),
         ("Rue du Commerce", "https://www.rueducommerce.fr/recherche/{}/"),
         ("Back Market", "https://www.backmarket.fr/fr-fr/search?q={}"),
         ("Boulanger", "https://www.boulanger.com/resultats?tr={}"),
         ("Carrefour", "https://www.carrefour.fr/s?q={}"),
         ("Auchan", "https://www.auchan.fr/recherche?text={}"),
         ("E.Leclerc", "https://www.e.leclerc/recherche?q={}"),
         ("LDLC", "https://www.ldlc.com/recherche/{}/"),
         ("eBay", "https://www.ebay.fr/sch/i.html?_nkw={}"),
         ("Cultura", "https://www.cultura.com/search/results?search_query={}"),
         ("Ubaldi", "https://www.ubaldi.com/recherche/{}.php"),
         ("Alternate", "https://www.alternate.fr/listing.xhtml?q={}"))


def search_links(q):
    """Adresse de recherche de chaque boutique ; le terme est entièrement encodé."""
    term = quote(q, safe="")
    return [{"name": name, "url": url.format(term)} for name, url in SHOPS]
