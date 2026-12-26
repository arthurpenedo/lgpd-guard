import pytest

from lgpd_guard.reconhecedores import reconhecer


def _tipos(texto: str) -> list[str]:
    return [e.tipo for e in reconhecer(texto)]


@pytest.mark.parametrize("texto", [
    "Date of birth: 12/03/1990",
    "DOB 12/03/1990",
    "The client was born on 12/03/1990",
])
def test_data_de_nascimento_em_ingles(texto):
    assert "DATA_NASCIMENTO" in _tipos(texto)


def test_data_sem_contexto_nao_e_nascimento():
    assert "DATA_NASCIMENTO" not in _tipos("Reunião marcada para 12/03/1990")
