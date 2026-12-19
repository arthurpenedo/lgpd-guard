import pytest

from lgpd_guard import validadores as v


@pytest.mark.parametrize("texto", [
    "12/03", "12/03/1988/1", "", "aa/bb/cccc", "١٢/٠٣/١٩٨٨", "12/03/19 8",
])
def test_data_valida_rejeita_formato_fora_de_dd_mm_aaaa(texto):
    assert v.data_valida(texto) is False


@pytest.mark.parametrize("texto,esperado", [
    ("1990-02-01", True), ("12-03-1988", True), ("12.03.1988", True),
    ("1990-13-01", False), ("31-02-1990", False), ("1990.02.01", False), ("12/03-1988", False),
])
def test_data_valida_aceita_iso_e_separadores_hifen_e_ponto(texto, esperado):
    assert v.data_valida(texto) is esperado


@pytest.mark.parametrize("frase", [
    "nascimento: 1990-02-01", "Nasci em 12-03-1988", "nasc. 12.03.1988",
])
def test_detector_acha_nascimento_em_iso_hifen_e_ponto(frase):
    from lgpd_guard.detector import Detector

    tipos = [e.tipo for e in Detector(usar_ner=False).detectar(frase)]
    assert tipos == ["DATA_NASCIMENTO"]


def test_data_com_ponto_sem_contexto_de_nascimento_nao_e_detectada():
    from lgpd_guard.detector import Detector

    assert Detector(usar_ner=False).detectar("versão 12.03.1988 do contrato") == []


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
