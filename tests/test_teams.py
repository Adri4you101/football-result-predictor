import pytest

from frp.teams import UnknownTeam, normalize


def test_normalize_aliases():
    assert normalize("Ath Madrid") == "Atlético de Madrid"
    assert normalize("Club Atlético de Madrid") == "Atlético de Madrid"
    assert normalize("Ath Bilbao") == "Athletic Club"
    assert normalize("  real madrid cf ") == "Real Madrid"


def test_normalize_unknown_fails():
    with pytest.raises(UnknownTeam, match="Made Up Team"):
        normalize("Made Up Team")
