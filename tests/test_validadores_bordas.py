import pytest

from lgpd_guard import validadores as v


@pytest.mark.parametrize("texto", [
    "12/03", "12/03/1988/1", "", "aa/bb/cccc", "١٢/٠٣/١٩٨٨", "12/03/19 8",
])
def test_data_valida_rejeita_formato_fora_de_dd_mm_aaaa(texto):
    assert v.data_valida(texto) is False


def test_data_valida_nao_quebra_com_digito_nao_ascii():
    assert v.data_valida("1²/03/1988") is False
