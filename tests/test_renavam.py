from lgpd_guard.detector import Detector
from lgpd_guard.validadores import renavam_valido


def _tipos(texto):
    return [(e.tipo, e.texto) for e in Detector().detectar(texto)]


def test_renavam_valido_e_invalido():
    assert renavam_valido("12345678900")
    assert not renavam_valido("12345678901")
    assert not renavam_valido("11111111111")
    assert not renavam_valido("1234567890")


def test_renavam_com_contexto_e_detectado():
    assert ("RENAVAM", "12345678900") in _tipos("O RENAVAM do carro é 12345678900.")


def test_numero_sem_contexto_nao_e_renavam():
    assert not [t for t in _tipos("Protocolo 12345678900 aberto") if t[0] == "RENAVAM"]


def test_renavam_com_digito_errado_nao_e_detectado():
    assert not [t for t in _tipos("renavam 12345678901") if t[0] == "RENAVAM"]


def test_renavam_antigo_de_9_digitos():
    assert renavam_valido("100000002")
    assert not renavam_valido("100000003")


def test_renavam_antigo_com_contexto_e_detectado_e_sem_contexto_nao():
    assert ("RENAVAM", "100000002") in _tipos("RENAVAM antigo: 100000002")
    assert not [t for t in _tipos("Pedido 100000002 enviado") if t[0] == "RENAVAM"]
