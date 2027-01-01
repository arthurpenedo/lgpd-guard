"""Dígitos árabe-índicos, devanágari etc. (`\\d` do Python casa) não podem esconder o dado pessoal."""

import pytest

from lgpd_guard.reconhecedores import reconhecer


def _trocar(texto: str, inicio: int) -> str:
    return texto.translate({ord(c): inicio + int(c) for c in "0123456789"})


@pytest.mark.parametrize("inicio", [0x0660, 0x06F0, 0x0966, 0x09E6])  # árabe-índico, persa, devanágari, bengali
def test_cpf_em_outro_alfabeto(inicio):
    texto = _trocar("cpf 529.982.247-25", inicio)
    achadas = reconhecer(texto)
    assert [e.tipo for e in achadas] == ["CPF"]
    assert achadas[0].texto == texto[4:]  # devolve o trecho original


def test_telefone_em_outro_alfabeto():
    assert "TELEFONE" in {e.tipo for e in reconhecer(_trocar("tel (11) 98765-4321", 0x0660))}


def test_posicoes_batem_com_o_texto_original():
    texto = _trocar("oi, cpf 529.982.247-25 fim", 0x0660)
    (e,) = [x for x in reconhecer(texto) if x.tipo == "CPF"]
    assert texto[e.inicio : e.fim] == e.texto


def test_letra_com_acento_nao_dispara_o_caminho_lento():
    assert [e.tipo for e in reconhecer("João, cpf 529.982.247-25")] == ["CPF"]
