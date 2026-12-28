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
    """Terme entièrement encodé (« / » et « & » compris) dans le chemin ou le paramètre."""
    from urllib.parse import quote
    from prix_common import SHOPS, search_links
    q = "téléviseur 55 & 4k/hdr #1"
    links = search_links(q)
    assert [x["name"] for x in links] == ["Amazon", "Fnac", "Darty", "Cdiscount", "Rue du Commerce", "Back Market",
                                          "Boulanger", "Carrefour", "Auchan", "E.Leclerc", "LDLC", "eBay", "Cultura",
                                          "Ubaldi", "Alternate"], links
    for x, (_, modele) in zip(links, SHOPS):
        assert x["url"] == modele.replace("{}", quote(q, safe="")), x
        u = urlsplit(x["url"])
        assert u.scheme == "https" and not u.fragment and "&" not in u.query and " " not in x["url"], x


def test_recherche_exacte():
    from prix_common import matching_deals
    titres = ["Console Switch2", "Console Switch 2", "Console Switch 20", "Console Switch20", "Casque audio",
              "CASQUÉ Sony", "Casquette"]
    offres = [{"title": x, "link": "https://www.dealabs.com/bons-plans/a"} for x in titres]
    found = lambda q: [x["title"] for x in matching_deals(offres, q)]  # noqa: E731
    for q in ("switch 2", "Switch2", "SWITCH  2"):
        assert found(q) == ["Console Switch2", "Console Switch 2"], (q, found(q))
    offres += [{"title": x, "link": "https://www.dealabs.com/bons-plans/a"}
               for x in ("Switch 20 avec 2 manettes", "Nintendo Switch + 2 jeux", "TV Samsung QLED 55 pouces")]
    assert found("switch 2") == ["Console Switch2", "Console Switch 2"], found("switch 2")
    assert found("samsung 55") == ["TV Samsung QLED 55 pouces"], found("samsung 55")
    offres += [{"title": x, "link": "https://www.dealabs.com/bons-plans/a"}
               for x in ("TV Samsung 4K 65 pouces", "iPhone 15 128Go")]
    assert found("samsung 4k") == ["TV Samsung 4K 65 pouces"], found("samsung 4k")
    assert found("iphone 128go") == ["iPhone 15 128Go"], found("iphone 128go")
    assert found("casque") == ["Casque audio", "CASQUÉ Sony"], found("casque")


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
    test_securite(); test_liens_de_recherche(); test_recherche_exacte(); test_suivis_corrompus_mis_de_cote(); print("ok")
