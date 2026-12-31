from types import SimpleNamespace

import pytest

from lgpd_guard.nomes import (
    _eh_pessoa_plausivel,
    _passa_filtro_gramatical,
    reconhecer_nomes,
)


@pytest.mark.parametrize(("texto", "esperado"), [
    ("Maria Souza", True),
    ("  Maria Souza.", True),
    ("Itaú", False),             # banco, não pessoa
    ("Banco Inter", False),      # começa por termo de lista
    ("", False),
    ("...", False),
    ("Fulano 123", False),       # dígito: não é nome
    ("12345", False),
])
def test_eh_pessoa_plausivel(texto, esperado):
    assert _eh_pessoa_plausivel(texto) is esperado


def _ent(palavras, texto_depois="", pos="PROPN"):
    """Span falso: só os atributos que o filtro usa."""
    nome = " ".join(palavras)
    texto = nome + texto_depois
    tokens = [SimpleNamespace(pos_=pos) for _ in palavras]

    class Span(list):
        end_char = len(nome)
        doc = SimpleNamespace(text=texto)

    return Span(tokens)


def test_filtro_rejeita_verbo_no_inicio_da_frase():
    assert _passa_filtro_gramatical(_ent(["Quero"], pos="VERB")) is False


def test_filtro_rejeita_palavra_unica_que_nao_e_nome_proprio():
    assert _passa_filtro_gramatical(_ent(["Comprei"], pos="NOUN")) is False


def test_filtro_rejeita_sobrenome_de_razao_social():
    assert _passa_filtro_gramatical(_ent(["Fonseca", "Costa"], " S.A. abriu")) is False
    assert _passa_filtro_gramatical(_ent(["Silva"], " Ltda")) is False


def test_filtro_aceita_nome_proprio_comum():
    assert _passa_filtro_gramatical(_ent(["Maria", "Souza"], " ligou ontem")) is True


def test_reconhecer_nomes_sem_ner_so_usa_regra_de_contexto():
    achados = reconhecer_nomes("Meu nome é Maria Souza e moro em Osasco.", usar_ner=False)
    assert all(e.fonte == "regra+contexto" for e in achados)


def test_ner_aparar_pontuacao_nas_bordas(monkeypatch):
    """O NER às vezes devolve ' Maria Souza.' com ponto/espaço; o trecho marcado deve ficar só com o nome."""
    from lgpd_guard import nomes

    texto = "Quem ligou foi: Maria Souza. Obrigado."
    ini = texto.index(": Maria") + 1
    fim = texto.index(" Obrigado")
    ent = SimpleNamespace(label_="PER", text=texto[ini:fim], start_char=ini, end_char=fim)
    def nlp(_t):
        return SimpleNamespace(ents=[ent])

    monkeypatch.setattr(nomes, "_carregar_spacy", lambda: nlp)
    monkeypatch.setattr(nomes, "_passa_filtro_gramatical", lambda _e: True)

    achados = [e for e in reconhecer_nomes(texto) if e.fonte == "ner"]
    assert [e.texto for e in achados] == ["Maria Souza"]
    assert texto[achados[0].inicio:achados[0].fim] == "Maria Souza"


def test_sem_spacy_instalado_segue_so_com_regras(monkeypatch):
    import sys

    from lgpd_guard import nomes

    nomes._carregar_spacy.cache_clear()
    monkeypatch.setitem(sys.modules, "spacy", None)  # import spacy -> ImportError
    try:
        assert nomes._carregar_spacy() is None
        assert nomes.spacy_disponivel() is False
    finally:
        nomes._carregar_spacy.cache_clear()


def test_invisivel_no_meio_do_nome_nao_esconde_o_dado():
    texto = "Meu nome é Ma\u200bria Souza e moro em Osasco."
    achados = reconhecer_nomes(texto, usar_ner=False)
    assert len(achados) == 1
    assert texto[achados[0].inicio:achados[0].fim] == "Ma\u200bria Souza"
    assert achados[0].texto == "Ma\u200bria Souza"
