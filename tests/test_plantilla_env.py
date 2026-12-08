from pathlib import Path


def test_env_example_sin_valores():
    """La plantilla se sube al repo: nunca debe llevar claves (van en .env, ignorado por git)."""
    for linea in (Path(__file__).parent.parent / ".env.example").read_text().splitlines():
        if linea.strip() and not linea.startswith("#"):
            nombre, _, valor = linea.partition("=")
            assert not valor.strip(), f"{nombre.strip()} tiene valor en .env.example"
