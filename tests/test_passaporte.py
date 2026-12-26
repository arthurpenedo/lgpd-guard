from lgpd_guard.detector import Detector


def _tipos(texto):
    return [(e.tipo, e.texto) for e in Detector().detectar(texto)]


def test_passaporte_com_contexto_e_detectado():
    assert ("PASSAPORTE", "FA123456") in _tipos("Meu passaporte é FA123456, válido até 2030")


def test_passaporte_em_ingles_com_contexto():
    assert ("PASSAPORTE", "FA123456") in _tipos("Passport number: FA123456")


def test_codigo_parecido_sem_contexto_nao_e_passaporte():
    assert not [t for t in _tipos("Pedido FA123456 enviado") if t[0] == "PASSAPORTE"]


def test_letras_ou_digitos_a_mais_nao_casam():
    assert not [t for t in _tipos("passaporte FAB123456 ou FA1234567") if t[0] == "PASSAPORTE"]
