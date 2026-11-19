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
    from prix_common import clean, clean_query, safe_url, web_offers_from
    assert clean_query("ps5; `id` $(x)") == "ps5 id (x)"
    assert clean("a‮b\nc") == "a b c"
    for bad in ("http://x.com", "https://u:p@x.com/", "https://127.0.0.1/", "https://localhost/", "https://a.b:8443/", "https://x.com/a b"):
        assert safe_url(bad) == "", bad
    assert safe_url("https://www.fnac.com/a?x=1")
    o = web_offers_from({"offers": [{"title": "ok", "price": "nan"}, {"title": "t", "price": 5, "shipping": True, "url": "https://u:p@x.fr/"}, "x"]}, "t")
    assert len(o) == 1 and o[0]["shipping"] is None and o[0]["url"] == ""


if __name__ == "__main__":
    test_flags(); test_condition(); test_securite(); print("ok")
