"""Tests de prix_common (stdlib). Lancer : python3 -I tests/test_prix_common.py"""
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def test_securite():
    from prix_common import clean, clean_query, safe_url
    assert clean_query("ps5; `id` $(x)") == "ps5 id (x)"
    assert clean("a\u202eb\nc") == "a b c"
    for bad in ("http://x.com", "https://u:p@x.com/", "https://127.0.0.1/", "https://localhost/", "https://a.b:8443/", "https://x.com/a b"):
        assert safe_url(bad) == "", bad
    assert safe_url("https://www.fnac.com/a?x=1")


def test_liens_de_recherche():
    """Terme entièrement encodé (« / » et « & » compris), une seule variable, boutiques exclues absentes."""
    from prix_common import search_links
    q = "téléviseur 55 & 4k/hdr #1"
    links = search_links(q)
    assert [x["name"] for x in links] == ["Amazon", "Alternate"], links
    for x in links:
        u = urlsplit(x["url"])
        assert u.scheme == "https" and not u.fragment and "/" not in u.query, x
        assert list(parse_qs(u.query).values()) == [[q]], x


def test_suivis_corrompus_mis_de_cote():
    import tempfile
    from prix_common import load_watches
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "watches.json"
        for texte in ('[{"id": ', '{"a": 1}'):
            f.write_text(texte)
            assert load_watches(f, move=False) == [] and f.exists()
            assert load_watches(f) == [] and not f.exists()
        assert sorted(p.read_text() for p in Path(d).iterdir()) == sorted(['[{"id": ', '{"a": 1}'])


if __name__ == "__main__":
    test_securite(); test_liens_de_recherche(); test_suivis_corrompus_mis_de_cote(); print("ok")
