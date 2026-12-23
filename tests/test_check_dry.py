"""Test de check.py --dry : ne lance aucun agent, ne consomme aucun quota, n'écrit rien dans le dossier d'état.
Lancer : python3 -I tests/test_check_dry.py. Pas de réseau : PRIX_PYTHON=/bin/false coupe la recherche,
et PRIX_MAXXING pointe vers une fausse commande qui journalise ses appels (la vraie commande n'est jamais lancée)."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def test_dry_ne_lance_pas_l_agent_web():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        state, log = base / "state", base / "appels.log"
        state.mkdir()
        fake = base / "fake-maxxing"
        fake.write_text('#!/bin/sh\necho "$@" >> "$FAKE_LOG"\nexit 1\n')
        fake.chmod(0o755)
        # un suivi qui demande la recherche web, jamais lancée depuis 20 h
        (state / "watches.json").write_text(json.dumps([{
            "id": "w1", "query": "switch oled", "threshold": 100, "condition": "tous", "web": True, "last_web": 0,
        }]))
        env = dict(os.environ, PRIX_STATE=str(state), PRIX_PYTHON="/bin/false",
                   PRIX_MAXXING=str(fake), FAKE_LOG=str(log))
        r = subprocess.run([sys.executable, "-I", str(HERE / "check.py"), "--dry"], env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr
        assert not log.exists(), "--dry a lancé la commande maxxing (agent web)"
        assert sorted(p.name for p in state.iterdir()) == ["watches.json"], "--dry a écrit dans le dossier d'état"
        assert json.loads((state / "watches.json").read_text())[0].get("last_web") == 0, "--dry a modifié watches.json"


if __name__ == "__main__":
    test_dry_ne_lance_pas_l_agent_web()
    print("ok", time.strftime("%H:%M:%S"))
