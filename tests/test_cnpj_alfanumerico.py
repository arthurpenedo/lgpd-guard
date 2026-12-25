from lgpd_guard import reconhecedores
from lgpd_guard.validadores import cnpj_valido


def test_cnpj_alfanumerico_da_receita_e_valido():
    assert cnpj_valido("12.ABC.345/01DE-35")
    assert cnpj_valido("12ABC34501DE35")


def test_cnpj_alfanumerico_com_digito_errado_e_invalido():
    assert not cnpj_valido("12.ABC.345/01DE-36")


def test_cnpj_numerico_antigo_continua_valido():
    assert cnpj_valido("11.222.333/0001-81")
    assert not cnpj_valido("11.222.333/0001-82")


def test_texto_qualquer_de_14_caracteres_nao_vira_cnpj():
    assert not cnpj_valido("ABCDEFGHIJKLMN")
    assert not cnpj_valido("AAAAAAAAAAAA00")


def test_reconhecedor_acha_cnpj_alfanumerico_no_texto():
    achados = []
    for r in reconhecedores.RECONHECEDORES:
        if r.tipo == "CNPJ":
            for m in r.padrao.finditer("A empresa 12.ABC.345/01DE-35 emitiu a nota"):
                if r.validador(m.group(0)):
                    achados.append(m.group(0))
    assert achados == ["12.ABC.345/01DE-35"]


def test_eszett_nao_vira_ss_no_cnpj():
    # "SS000000000043" e valido; "ß" em maiusculas vira "SS", entao "ß000000000043" nao pode passar
    assert cnpj_valido("SS000000000043")
    assert not cnpj_valido("ß000000000043")
