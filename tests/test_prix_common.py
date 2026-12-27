"""Tests de prix_common.flag (stdlib). Lancer : python3 -I tests/test_prix_common.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from prix_common import flag


def test_flags():
    offers = [
        {"title": "Console Switch OLED", "price": 300.0, "seller": "Fnac"},
        {"title": "Console Switch OLED", "price": 310.0, "seller": "Boulanger"},
        {"title": "Console Switch OLED", "price": 320.0, "seller": "Darty"},
        {"title": "Coque pour Switch OLED", "price": 12.0, "seller": "AliExpress"},
        {"title": "Console Switch OLED", "price": 20.0, "seller": "X"},
    ]
    flag(offers, "switch oled")
    assert "marketplace-bas-de-gamme" in offers[3]["flags"]
    assert "forfait-ou-accessoire" in offers[3]["flags"]
    assert "prix-anormal" in offers[4]["flags"]
    assert offers[0]["flags"] == [] and offers[0]["condition"] == "neuf"


def test_condition():
    o = [{"title": "Switch reconditionné", "price": 200.0, "seller": ""}]
    flag(o, "switch")
    assert o[0]["condition"] == "reconditionné"


def test_securite():
    from prix_common import clean, clean_query, safe_url
    assert clean_query("ps5; `id` $(x)") == "ps5 id (x)"
    assert clean("a‮b\nc") == "a b c"
    for bad in ("http://x.com", "https://u:p@x.com/", "https://127.0.0.1/", "https://localhost/", "https://a.b:8443/", "https://x.com/a b"):
        assert safe_url(bad) == "", bad
    assert safe_url("https://www.fnac.com/a?x=1")


def _o(seller="Fnac", shipping=None, price=300.0, source="A"):
    return {"title": "Console Switch OLED", "price": price, "shipping": shipping, "seller": seller, "url": "", "source": source}


def test_port_inconnu_jamais_gratuit():
    from prix_common import best, finalize
    offers = finalize([_o("A", None, 300.0), _o("B", 5.0, 300.0), _o("C", 0.0, 310.0)], "switch oled")
    inconnu = next(o for o in offers if o["seller"] == "A")
    assert inconnu["shipping"] is None and inconnu["total"] == 300.0
    w = {"query": "switch oled", "threshold": 100, "condition": "tous"}
    assert best({"offers": offers}, w)["seller"] == "B"


def test_doublons_regroupes():
    from prix_common import finalize
    offers = finalize([_o(source="A"), _o(shipping=4.0, source="B"), _o(source="C"), _o("Darty")], "switch oled")
    fnac = [o for o in offers if o["seller"] == "Fnac"]
    assert len(offers) == 2 and len(fnac) == 1
    assert fnac[0]["duplicates"] == 2 and fnac[0]["shipping"] == 4.0 and fnac[0]["total"] == 304.0


def test_filtre_des_sources():
    import json, tempfile
    from prix_common import EXCLUDED, SOURCES, enabled_sources
    with tempfile.TemporaryDirectory() as d:
        state = Path(d)
        assert list(SOURCES) == ["ldlc"] and not set(SOURCES) & set(EXCLUDED)
        assert enabled_sources(state) == ["ldlc"]
        for ancien in (["ldlc", "inconnue", "bing"], ["bing", "cdiscount"]):  # réglages d'une version précédente
            (state / "settings.json").write_text(json.dumps({"sources": ancien}))
            assert enabled_sources(state) == ["ldlc"]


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
    test_flags(); test_condition(); test_securite(); test_port_inconnu_jamais_gratuit(); test_doublons_regroupes(); test_filtre_des_sources(); test_suivis_corrompus_mis_de_cote(); print("ok")
