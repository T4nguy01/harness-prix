"""Tests du parseur RSS, du cache et du dédoublonnage des alertes. Lancer : python3 -I tests/test_deals.py
Aucune requête réseau : extrait XML écrit à la main et cache deals.json préparé."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import deals  # noqa: E402

XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:media="http://search.yahoo.com/mrss/" xmlns:pepper="http://www.pepper.com/rss" version="2.0"><channel>
<item><category><![CDATA[Jeux]]></category><pepper:merchant name="Amazon" price="1 299,90€"/>
<media:content url="https://static-pepper.dealabs.com/a.jpg"/><title><![CDATA[Console Switch 2]]></title>
<description><![CDATA[<strong>1 299,90€ - Amazon</strong><br />Ancien prix 1500€]]></description>
<link>https://www.dealabs.com/bons-plans/switch-1?utm_source=rss&amp;utm_content=x</link>
<pubDate>Mon, 28 Dec 2026 00:15:22 +0100</pubDate></item>
<item><media:content url="http://img.example.com/b.jpg"/><title>Offre sans prix</title>
<description><![CDATA[<strong>À propos</strong> 10€]]></description><link>https://www.dealabs.com/bons-plans/b-2</link></item>
<item><title>Lien non sécurisé</title><link>http://www.dealabs.com/bons-plans/c-3</link></item>
</channel></rss>""".encode()


def test_parse():
    a, b = deals.parse(XML)
    assert (a["price"], a["shop"], a["category"]) == (1299.9, "Amazon", "Jeux")
    assert a["link"] == "https://www.dealabs.com/bons-plans/switch-1" and a["image"] == "https://static-pepper.dealabs.com/a.jpg"
    assert a["date"] == 1798413322
    assert b["price"] is None and b["image"] == "" and b["date"] is None
    for bad in (b"<html></html>", b'<!DOCTYPE x [<!ENTITY a "b">]><rss></rss>', b"<rss>" + b" " * deals.MAX_BODY):
        try:
            deals.parse(bad)
        except ValueError:
            continue
        raise AssertionError(bad[:40])


def test_un_appel_par_30_minutes():
    calls = []

    def fail():
        calls.append(1)
        raise OSError("hors ligne")

    original = deals._download
    try:
        with tempfile.TemporaryDirectory() as d:
            deals._download = lambda: XML
            got = deals.fetch_deals(d)
            assert len(got["deals"]) == 2 and (Path(d) / "deals.json").stat().st_mode & 0o777 == 0o600
            deals._download = fail
            assert deals.fetch_deals(d)["error"] == "" and not calls  # cache récent : aucun appel
            got = deals.fetch_deals(d, max_age=0)
            assert got["error"] == "unreachable" and len(got["deals"]) == 2  # anciennes offres gardées
            deals.fetch_deals(d)
            assert len(calls) == 1  # un échec compte comme un appel
    finally:
        deals._download = original


def test_alertes_dedoublonnees():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        state, log = base / "state", base / "appels.log"
        state.mkdir()
        offers = [{"title": "Console Switch 2", "price": 399.0, "shop": "A", "link": "https://www.dealabs.com/bons-plans/a"},
                  {"title": "Console Switch 2 pack", "price": 600.0, "shop": "B", "link": "https://www.dealabs.com/bons-plans/b"}]
        (state / "deals.json").write_text(json.dumps({"tried": time.time(), "fetched": time.time(), "deals": offers}))
        (state / "watches.json").write_text(json.dumps([
            {"id": "d1", "kind": "deal", "query": "switch", "threshold": 450},
            {"id": "d2", "kind": "deal", "query": "console", "threshold": 450}]))
        fake = base / "fake-maxxing"
        fake.write_text('#!/bin/sh\necho "$@" >> "$FAKE_LOG"\n')
        fake.chmod(0o755)
        env = dict(os.environ, PRIX_STATE=str(state), PRIX_MAXXING=str(fake), FAKE_LOG=str(log))
        for _ in range(2):
            r = subprocess.run([sys.executable, "-I", str(HERE / "check.py"), "--deals"], env=env, capture_output=True, text=True, timeout=60)
            assert r.returncode == 0, r.stderr
        calls = log.read_text().splitlines()
        assert len(calls) == 1 and "/bons-plans/a" in calls[0], calls  # ni au 2e passage, ni par le 2e suivi
        assert json.loads((state / "watches.json").read_text())[0]["seen"] == ["https://www.dealabs.com/bons-plans/a"]


def test_fiche_produit():
    """Tous les mots cherchés dans le titre, sans casse ni accents ; prix enregistrés des bons plans seulement."""
    import api
    link = "https://www.dealabs.com/bons-plans/"
    offers = [{"title": "Téléviseur SAMSUNG 55 pouces", "price": 500.0, "shop": "A", "link": link + "a"},
              {"title": "televiseur Samsung 55", "price": None, "shop": "", "link": link + "b"},
              {"title": "Téléviseur Samsung 65", "price": 100.0, "shop": "", "link": link + "c"},
              {"title": "Téléviseur Samsung 2055", "price": 90.0, "shop": "", "link": link + "d"},
              {"title": "Téléviseur Samsung 55", "price": 80.0, "shop": "", "link": ""}]
    got = api._pc.matching_deals(offers, "TELEVISEUR samsung 55")
    assert [x["link"][-1] for x in got] == ["a", "b"], got
    with tempfile.TemporaryDirectory() as d:
        api._deals_mod._record(d, offers[:3], 1000)
        api._deals_mod._record(d, offers[:1], 2000)  # même lien, même prix : pas de doublon
        assert len(api._deals_mod.history(d)) == 2
        (Path(d) / "deals.json").write_text(json.dumps({"tried": time.time(), "fetched": time.time(), "deals": offers}))
        p = api.handle({"state_dir": d}, "GET", "product", {"q": "téléviseur samsung 55"}, None)
        assert len(p["deals"]) == 2 and p["count"] == 1 and p["low"]["price"] == 500.0, p
        r = api.handle({"state_dir": d}, "GET", "deals", {"q": "samsung", "sort": "price_desc", "max_price": "200"}, None)
        assert [x["price"] for x in r["deals"]] == [100.0, 90.0, 80.0][:len(r["deals"])] and r["deals"], r
        w = api.handle({"state_dir": d}, "POST", "watches", {}, {"kind": "price", "query": "switch", "threshold": 10})
        assert w["error"] == "price_unavailable", w


def test_aucune_boutique_appelee():
    """Chercher un produit construit les liens sans appeler une seule adresse (urlopen et connexions interdits)."""
    import socket
    import urllib.request
    import api

    def interdit(*a, **k):
        raise AssertionError(f"appel réseau : {a}")

    saved = urllib.request.urlopen, urllib.request.OpenerDirector.open, socket.socket.connect
    urllib.request.urlopen = urllib.request.OpenerDirector.open = socket.socket.connect = interdit
    try:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "deals.json").write_text(json.dumps({"tried": time.time(), "fetched": time.time(), "deals": []}))
            p = api.handle({"state_dir": d}, "GET", "product", {"q": "casque"}, None)
            assert len(p["shops"]) == 14, p
    finally:
        urllib.request.urlopen, urllib.request.OpenerDirector.open, socket.socket.connect = saved


def test_alertes_concurrentes():
    """Deux écritures en même temps gardent les deux alertes (lecture ralentie pour forcer le chevauchement)."""
    import threading
    import api
    original = api._pc.load_watches

    def lent(*a, **k):
        ws = original(*a, **k)
        time.sleep(0.2)
        return ws

    api._pc.load_watches = lent
    try:
        with tempfile.TemporaryDirectory() as d:
            fils = [threading.Thread(target=api.handle, args=({"state_dir": d}, "POST", "watches", {},
                                                             {"query": q, "threshold": 10})) for q in ("casque", "clavier")]
            for x in fils:
                x.start()
            for x in fils:
                x.join()
            ws = json.loads((Path(d) / "watches.json").read_text())
            assert sorted(w["query"] for w in ws) == ["casque", "clavier"], ws
            assert not list(Path(d).glob("*.tmp"))
    finally:
        api._pc.load_watches = original


if __name__ == "__main__":
    test_aucune_boutique_appelee(); test_alertes_concurrentes(); test_parse(); test_un_appel_par_30_minutes(); test_alertes_dedoublonnees(); test_fiche_produit(); print("ok")
