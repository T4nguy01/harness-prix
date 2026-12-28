"""Tests de check.py : sans option rien n'est lu ; --dry n'écrit rien ; alertes et pause avec --deals.
Lancer : python3 -I tests/test_check_dry.py. Pas de réseau : cache deals.json préparé,
et PRIX_MAXXING pointe vers une fausse commande qui journalise ses appels (la vraie commande n'est jamais lancée)."""
import fcntl, json, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def test_sans_option_aucune_boutique():
    """Sans --deals (ancienne tâche de 6 heures) : message, code 0, aucune commande, aucune écriture."""
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        state, log = base / "state", base / "appels.log"
        state.mkdir()
        avant = json.dumps([{"id": "w1", "query": "switch oled", "threshold": 100},
                            {"id": "d1", "kind": "deal", "query": "switch", "threshold": 450}])
        (state / "watches.json").write_text(avant)
        fake = base / "fake-maxxing"
        fake.write_text('#!/bin/sh\necho "$@" >> "$FAKE_LOG"\n')
        fake.chmod(0o755)
        env = dict(os.environ, PRIX_STATE=str(state), PRIX_MAXXING=str(fake), FAKE_LOG=str(log))
        for args in ([], ["--dry"]):
            r = subprocess.run([sys.executable, "-I", str(HERE / "check.py"), *args], env=env,
                               capture_output=True, text=True, timeout=60)
            assert r.returncode == 0 and not r.stderr, r.stderr
            assert r.stdout.strip() == "aucune boutique lue, suivi de prix désactivé", r.stdout
        assert not log.exists()
        assert sorted(p.name for p in state.iterdir()) == ["watches.json"]
        assert (state / "watches.json").read_text() == avant


def test_alerte_non_envoyee_et_pause():
    """Envoi au fil en échec : l'offre n'est pas marquée annoncée. Une alerte en pause est ignorée."""
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        state = base / "state"
        state.mkdir()
        offre = {"title": "Console Switch", "price": 399.0, "shop": "A", "link": "https://www.dealabs.com/bons-plans/a"}
        (state / "deals.json").write_text(json.dumps({"tried": time.time(), "fetched": time.time(), "deals": [offre]}))
        (state / "watches.json").write_text(json.dumps([
            {"id": "d1", "kind": "deal", "query": "switch", "threshold": 450},
            {"id": "d2", "kind": "deal", "query": "console", "threshold": 450, "paused": True}]))
        fake = base / "fake-maxxing"
        fake.write_text("#!/bin/sh\nexit 1\n")
        fake.chmod(0o755)
        env = dict(os.environ, PRIX_STATE=str(state), PRIX_MAXXING=str(fake))
        r = subprocess.run([sys.executable, "-I", str(HERE / "check.py"), "--deals"], env=env,
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0 and "envoi de l'alerte échoué: switch" in r.stdout, r.stdout + r.stderr
        assert "en pause: console" in r.stdout, r.stdout
        assert "seen" not in json.loads((state / "watches.json").read_text())[0]
        assert (state / ".check.lock").stat().st_mode & 0o777 == 0o600


def test_mode_deals():
    """--deals : les anciens suivis de prix ne sont ni lus ni modifiés ; --dry n'écrit rien ; verrou exclusif.
    Cache deals.json récent : aucun appel réseau."""
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        state, log = base / "state", base / "appels.log"
        state.mkdir()
        prix = {"id": "p1", "query": "switch", "threshold": 100}
        avant = json.dumps([prix, {"id": "d1", "kind": "deal", "query": "switch", "threshold": 450}])
        (state / "watches.json").write_text(avant)
        fake = base / "fake-maxxing"
        fake.write_text('#!/bin/sh\necho "$@" >> "$FAKE_LOG"\n')
        fake.chmod(0o755)
        env = dict(os.environ, PRIX_STATE=str(state), PRIX_MAXXING=str(fake), FAKE_LOG=str(log))

        def run(*args):
            r = subprocess.run([sys.executable, "-I", str(HERE / "check.py"), *args], env=env,
                               capture_output=True, text=True, timeout=60)
            assert r.returncode == 0, r.stderr
            return r.stdout

        out = run("--deals", "--dry")
        assert "à collecter" in out and "bon plan" in out and "à vérifier: switch" not in out, out
        assert sorted(p.name for p in state.iterdir()) == ["watches.json"] and not log.exists()
        assert (state / "watches.json").read_text() == avant

        offre = {"title": "Console Switch", "price": 399.0, "shop": "A", "link": "https://www.dealabs.com/bons-plans/a"}
        (state / "deals.json").write_text(json.dumps({"tried": time.time(), "fetched": time.time(), "deals": [offre]}))
        lock = os.open(state / ".check.lock", os.O_WRONLY | os.O_CREAT, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert "déjà en cours" in run("--deals") and not log.exists()
        os.close(lock)
        run("--deals")
        calls = log.read_text().splitlines()
        assert len(calls) == 1 and calls[0].startswith("feed post"), calls
        after = json.loads((state / "watches.json").read_text())
        assert after[0] == prix and after[1]["seen"] == [offre["link"]], after


def test_verrou_des_alertes():
    """La tâche planifiée attend le verrou des alertes tenu par la page avant de lire et d'écrire watches.json."""
    with tempfile.TemporaryDirectory() as d:
        state = Path(d)
        (state / "deals.json").write_text(json.dumps({"tried": time.time(), "fetched": time.time(), "deals": []}))
        (state / "watches.json").write_text("[]")
        lock = os.open(state / ".watches.lock", os.O_WRONLY | os.O_CREAT, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        p = subprocess.Popen([sys.executable, "-I", str(HERE / "check.py"), "--deals"],
                             env=dict(os.environ, PRIX_STATE=d), stdout=subprocess.PIPE, text=True)
        try:
            p.wait(timeout=2)
            raise AssertionError("check.py n'a pas attendu le verrou")
        except subprocess.TimeoutExpired:
            pass
        os.close(lock)
        p.communicate(timeout=60)
        assert p.returncode == 0


if __name__ == "__main__":
    test_verrou_des_alertes()
    test_sans_option_aucune_boutique()
    test_alerte_non_envoyee_et_pause()
    test_mode_deals()
    print("ok", time.strftime("%H:%M:%S"))
