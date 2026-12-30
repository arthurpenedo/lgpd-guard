import pytest

from lgpd_guard import validadores as v

VALIDADORES = [
    v.cpf_valido, v.cnpj_valido, v.pis_valido, v.cnh_valida, v.renavam_valido, v.titulo_valido,
    v.luhn_valido, v.ip_valido, v.ip6_valido, v.ddd_valido, v.data_valida,
]


@pytest.mark.parametrize("validador", VALIDADORES, ids=lambda f: f.__name__)
@pytest.mark.parametrize("valor", [None, 123, 1.5, b"52998224725", [], ""])
def test_validador_com_tipo_errado_devolve_false(validador, valor):
    assert validador(valor) is False
