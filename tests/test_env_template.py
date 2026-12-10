from pathlib import Path


def test_env_example_has_no_values():
    """The template is committed: it must never carry keys (they go in .env, ignored by git)."""
    for line in (Path(__file__).parent.parent / ".env.example").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            name, _, value = line.partition("=")
            assert not value.strip(), f"{name.strip()} has a value in .env.example"
