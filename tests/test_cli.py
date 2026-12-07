import subprocess
import sys


def test_cli_sin_argumentos_muestra_ayuda():
    r = subprocess.run([sys.executable, "-m", "frp"], capture_output=True, text=True)
    assert r.returncode != 0
    assert "actualizar" in (r.stdout + r.stderr)
