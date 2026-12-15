import subprocess
import sys


def test_cli_without_arguments_shows_help():
    r = subprocess.run([sys.executable, "-m", "frp"], capture_output=True, text=True)
    assert r.returncode != 0
    assert "update" in (r.stdout + r.stderr)


def test_copa_kicktipp_starts_at_round_of_32():
    # Since 2026-12-15 the pool also counts the Copa round of 32 (single matches, scored after penalties)
    from frp.cli import KICKTIPP_ROUNDS
    assert KICKTIPP_ROUNDS["Copa"] == {"round-of-32", "round-of-16", "quarterfinals", "semifinals", "final"}
