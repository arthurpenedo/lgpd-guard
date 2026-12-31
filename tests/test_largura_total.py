"""Dígitos e sinais em largura total (fullwidth) não podem esconder o dado pessoal."""

from lgpd_guard.reconhecedores import reconhecer


def _tipos(texto):
    return {e.tipo for e in reconhecer(texto)}


def test_cpf_com_digitos_largura_total():
    achadas = reconhecer("cpf ５２９.９８２.２４７-２５")
    assert [e.tipo for e in achadas] == ["CPF"]
    assert achadas[0].texto == "５２９.９８２.２４７-２５"  # devolve o trecho original


def test_telefone_largura_total():
    assert "TELEFONE" in _tipos("tel (１１) ９８７６５-４３２１")


def test_email_largura_total():
    assert "EMAIL" in _tipos("escreva para ａ＠ｂ.com")


def test_posicoes_batem_com_o_texto_original():
    texto = "oi, cpf ５２９.９８２.２４７-２５ fim"
    (e,) = [x for x in reconhecer(texto) if x.tipo == "CPF"]
    assert texto[e.inicio : e.fim] == e.texto


def test_texto_ascii_continua_igual():
    assert [e.tipo for e in reconhecer("cpf 529.982.247-25")] == ["CPF"]
