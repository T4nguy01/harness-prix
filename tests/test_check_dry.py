"""Test de check.py --dry : n'appelle pas la commande maxxing, n'écrit rien dans le dossier d'état, ignore les suivis en pause.
Lancer : python3 -I tests/test_check_dry.py. Pas de réseau : PRIX_PYTHON pointe vers une fausse recherche,
et PRIX_MAXXING pointe vers une fausse commande qui journalise ses appels (la vraie commande n'est jamais lancée)."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def test_dry_et_pause():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        state, log = base / "state", base / "appels.log"
        state.mkdir()
        fake = base / "fake-maxxing"
        fake.write_text('#!/bin/sh\necho "$@" >> "$FAKE_LOG"\nexit 1\n')
        fake.chmod(0o755)
        avant = json.dumps([
            {"id": "w1", "query": "switch oled", "threshold": 100, "condition": "tous"},
            {"id": "w2", "query": "ps5 slim", "threshold": 100, "condition": "tous", "paused": True},
        ])
        (state / "watches.json").write_text(avant)
        worker = base / "fake-python"
        worker.write_text('#!/bin/sh\necho worker >> "$FAKE_LOG"\n')
        worker.chmod(0o755)
        env = dict(os.environ, PRIX_STATE=str(state), PRIX_PYTHON=str(worker),
                   PRIX_MAXXING=str(fake), FAKE_LOG=str(log))
        r = subprocess.run([sys.executable, "-I", str(HERE / "check.py"), "--dry"], env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr
        assert "en pause: ps5 slim" in r.stdout and "échec: ps5 slim" not in r.stdout, r.stdout
        assert "à vérifier: switch oled" in r.stdout, r.stdout
        assert not log.exists(), "--dry a lancé la recherche ou la commande maxxing"
        assert sorted(p.name for p in state.iterdir()) == ["watches.json"], "--dry a écrit dans le dossier d'état"
        assert (state / "watches.json").read_text() == avant, "--dry a modifié watches.json"


def test_alerte_non_envoyee():
    """Envoi au fil en échec : last_alert n'est pas posé. Fausse recherche et fausse commande maxxing."""
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        state = base / "state"  # créé par ce test : check.py exige un suivi existant
        state.mkdir()
        (state / "watches.json").write_text(json.dumps([{"id": "w1", "query": "switch", "threshold": 100}]))
        res = json.dumps({"status": "done", "offers": [{"title": "Switch", "total": 50, "shipping": 0, "source": "A", "flags": []}]})
        worker, fake = base / "fake-python", base / "fake-maxxing"
        worker.write_text(f"#!/bin/sh\necho '{res}' > \"$2/search-$3.json\"\n")
        fake.write_text("#!/bin/sh\nexit 1\n")
        worker.chmod(0o755)
        fake.chmod(0o755)
        env = dict(os.environ, PRIX_STATE=str(state), PRIX_PYTHON=str(worker), PRIX_MAXXING=str(fake))
        r = subprocess.run([sys.executable, "-I", str(HERE / "check.py")], env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0 and "envoi de l'alerte échoué" in r.stdout, r.stdout + r.stderr
        w = json.loads((state / "watches.json").read_text())[0]
        assert w.get("last_alert") is None and w["last_best"]["total"] == 50, w
        assert (state / ".check.lock").stat().st_mode & 0o777 == 0o600


if __name__ == "__main__":
    test_dry_et_pause()
    test_alerte_non_envoyee()
    print("ok", time.strftime("%H:%M:%S"))
