import pytest

from lgpd_guard.entidades import Entidade


def test_tipo_desconhecido_e_rejeitado():
    with pytest.raises(ValueError, match="tipo desconhecido"):
        Entidade(0, 3, "SENHA", "abc")


@pytest.mark.parametrize(("inicio", "fim"), [(5, 5), (7, 3), (-1, 2)])
def test_posicoes_invalidas_sao_rejeitadas(inicio, fim):
    with pytest.raises(ValueError, match="posições inválidas"):
        Entidade(inicio, fim, "CPF", "x")


def test_sobrepoe_so_quando_os_trechos_se_cruzam():
    a = Entidade(0, 5, "CPF", "12345")
    assert a.sobrepoe(Entidade(4, 8, "CEP", "5678"))
    assert not a.sobrepoe(Entidade(5, 8, "CEP", "678"))  # encostar não é sobrepor


def test_to_dict_traz_todos_os_campos():
    d = Entidade(1, 4, "EMAIL", "a@b", 0.9, "ner").to_dict()
    assert d == {"inicio": 1, "fim": 4, "tipo": "EMAIL", "texto": "a@b", "confianca": 0.9, "fonte": "ner"}
