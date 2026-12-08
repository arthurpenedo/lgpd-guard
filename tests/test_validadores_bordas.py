import pytest

from lgpd_guard import validadores as v


@pytest.mark.parametrize("texto", [
    "12/03", "12/03/1988/1", "", "aa/bb/cccc", "١٢/٠٣/١٩٨٨", "12/03/19 8",
])
def test_data_valida_rejeita_formato_fora_de_dd_mm_aaaa(texto):
    assert v.data_valida(texto) is False


@pytest.mark.parametrize("valor", [None, 11, 1.5, b"11"])
def test_ddd_e_data_com_tipo_errado_devolvem_false(valor):
    assert v.ddd_valido(valor) is False
    assert v.data_valida(valor) is False


def test_data_valida_nao_quebra_com_digito_nao_ascii():
    assert v.data_valida("1²/03/1988") is False


def test_digitos_nao_ascii_e_none_nao_validam_documento():
    ar = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
    assert v.cpf_valido("52998224725") is True
    assert v.cpf_valido("52998224725".translate(ar)) is False
    assert v.cnpj_valido("11222333000181".translate(ar)) is False
    assert v.cpf_valido(None) is False and v.cnpj_valido(None) is False and v.luhn_valido(None) is False
