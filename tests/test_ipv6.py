import pytest

from lgpd_guard.detector import Detector
from lgpd_guard.validadores import ip6_valido


@pytest.mark.parametrize("ip, esperado", [
    ("2001:db8::1", True),
    ("2804:14d:5c80:1234:abcd:ef01:2345:6789", True),
    ("fe80::1ff:fe23:4567:890a", True),
    ("::1", False),
    ("::", False),
    ("12:30:45", False),
    ("abc:def", False),
    ("2001:db8::zz", False),
    (None, False),
])
def test_ip6_valido(ip, esperado):
    assert ip6_valido(ip) is esperado


def _tipos(texto):
    return [e.tipo for e in Detector(usar_ner=False).detectar(texto)]


def test_ipv6_com_contexto_e_detectado():
    assert "IP" in _tipos("O usuário acessou pelo IP 2804:14d:5c80:1234:abcd:ef01:2345:6789 ontem")


def test_ipv6_sem_contexto_nao_e_detectado():
    assert "IP" not in _tipos("Valor da constante: 2804:14d:5c80:1234:abcd:ef01:2345:6789")


def test_horario_com_contexto_de_ip_nao_vira_ip():
    assert "IP" not in _tipos("Login às 12:30:45 de ontem")
