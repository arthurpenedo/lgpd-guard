"""Dígito verificador do título de eleitor, com a exceção de SP (01) e MG (02) quando o resto dá 0."""
import pytest

from lgpd_guard.validadores import titulo_valido


@pytest.mark.parametrize("titulo", [
    "000158380116",  # SP: primeiro resto dá 0, o dígito vira 1 (e não 0)
    "000237570141",  # SP: segundo resto dá 0, o dígito vira 1
    "0001 5838 0116",
])
def test_excecao_de_sp_e_mg_e_aceita(titulo):
    assert titulo_valido(titulo)


@pytest.mark.parametrize("titulo", [
    "000158380106",  # mesmo número, mas com o 1º dígito 0 (regra comum, errada em SP)
    "000237570140",  # mesmo número, mas com o 2º dígito 0
    "000158382916",  # UF 29 não existe
    "000158380016",  # UF 00 não existe
    "111111111111",  # dígitos repetidos
    "00015838011",  # 11 dígitos
    "",
])
def test_titulo_invalido_e_recusado(titulo):
    assert not titulo_valido(titulo)
