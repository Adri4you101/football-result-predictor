import subprocess
import sys


def test_cli_without_arguments_shows_help():
    r = subprocess.run([sys.executable, "-m", "frp"], capture_output=True, text=True)
    assert r.returncode != 0
    assert "update" in (r.stdout + r.stderr)
