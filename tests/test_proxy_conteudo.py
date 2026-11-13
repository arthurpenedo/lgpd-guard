from collections import Counter

from lgpd_guard.detector import Detector
from lgpd_guard.proxy import _anonimizar_conteudo
from lgpd_guard.pseudonimizador import Cofre, Pseudonimizador


def _pseudo():
    return Pseudonimizador(Detector(usar_ner=False)), Cofre()


def test_conteudo_que_nao_e_texto_nem_lista_passa_intacto():
    p, cofre = _pseudo()
    tipos = Counter()
    assert _anonimizar_conteudo(None, p, cofre, tipos) is None
    assert _anonimizar_conteudo(42, p, cofre, tipos) == 42
    assert not tipos


def test_partes_multimodais_anonimizam_so_o_texto():
    p, cofre = _pseudo()
    tipos = Counter()
    imagem = {"type": "image_url", "image_url": {"url": "http://x/y.png"}}
    partes = [{"type": "text", "text": "meu email é ana@exemplo.com"}, imagem]
    saida = _anonimizar_conteudo(partes, p, cofre, tipos)
    assert "ana@exemplo.com" not in saida[0]["text"]
    assert saida[1] == imagem
    assert tipos["EMAIL"] == 1
    assert partes[0]["text"] == "meu email é ana@exemplo.com"  # a entrada original não muda
