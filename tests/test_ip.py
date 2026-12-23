import pytest

from lgpd_guard.detector import Detector
from lgpd_guard.pseudonimizador import Cofre
from lgpd_guard.validadores import ip_valido


@pytest.mark.parametrize("ip, esperado", [
    ("192.168.0.10", True),
    ("8.8.8.8", True),
    ("256.1.1.1", False),
    ("1.2.3", False),
    ("1.2.3.4.5", False),
    ("01.02.03.04", False),
    ("0.0.0.0", False),
    ("255.255.255.255", False),
    ("a.b.c.d", False),
    (None, False),
])
def test_ip_valido(ip, esperado):
    assert ip_valido(ip) is esperado


def _tipos(texto):
    return [e.tipo for e in Detector(usar_ner=False).detectar(texto)]


def test_ip_com_contexto_e_detectado():
    assert _tipos("O cliente acessou do IP 189.40.12.7 ontem") == ["IP"]


def test_ip_sem_contexto_nao_e_detectado():
    assert _tipos("Versão 1.2.3.4 do aplicativo") == []


def test_ip_invalido_com_contexto_nao_e_detectado():
    assert _tipos("IP 999.1.1.1 inválido") == []


def test_versao_com_cinco_partes_nao_vira_ip():
    assert _tipos("IP da build 10.0.1.2.3") == []


def test_pseudonimizador_nao_mistura_ips_parecidos():
    cofre = Cofre()
    d = Detector(usar_ner=False)
    textos = ["IP 11.0.1.1", "IP 1.10.1.1"]
    marcadores = []
    for t in textos:
        marcadores += [cofre.marcador_para(e) for e in d.detectar(t)]
    assert marcadores == ["<IP_1>", "<IP_2>"]
