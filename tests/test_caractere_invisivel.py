import pytest

from lgpd_guard.detector import Detector


@pytest.mark.parametrize("invisivel", ["\u200b", "\u200d", "\u2060", "\ufeff", "\u00ad"])
def test_cpf_com_invisivel_no_meio_e_achado(invisivel):
    texto = f"cpf 529{invisivel}.982.247-25 do cliente"
    achados = Detector().detectar(texto)
    assert [e.tipo for e in achados] == ["CPF"]
    e = achados[0]
    assert texto[e.inicio:e.fim] == e.texto
    assert texto[e.fim:] == " do cliente"


def test_texto_sem_invisivel_nao_muda():
    achados = Detector().detectar("cpf 529.982.247-25 do cliente")
    assert [(e.inicio, e.fim) for e in achados] == [(4, 18)]


def test_invisivel_em_texto_sem_dado_nao_gera_achado():
    assert Detector().detectar("ola\u200b mundo") == []
