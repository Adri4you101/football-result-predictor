import pytest

from frp.equipos import EquipoDesconocido, normalizar


def test_normalizar_alias():
    assert normalizar("Ath Madrid") == "Atlético de Madrid"
    assert normalizar("Club Atlético de Madrid") == "Atlético de Madrid"
    assert normalizar("Ath Bilbao") == "Athletic Club"
    assert normalizar("  real madrid cf ") == "Real Madrid"


def test_normalizar_desconocido_falla():
    with pytest.raises(EquipoDesconocido, match="Equipo Inventado"):
        normalizar("Equipo Inventado")
