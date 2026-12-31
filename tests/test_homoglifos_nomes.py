from lgpd_guard.nomes import reconhecer_nomes


def test_letra_cirilica_no_nome_nao_esconde_o_dado():
    texto = "Meu nome é M\u0430ria Souza e moro em Osasco."  # 'а' cirílico no lugar do 'a'
    achados = reconhecer_nomes(texto, usar_ner=False)
    assert [e.texto for e in achados] == ["M\u0430ria Souza"]  # devolve o texto original
    assert texto[achados[0].inicio:achados[0].fim] == achados[0].texto


def test_gatilho_com_letra_cirilica():
    texto = "Meu n\u043eme é Maria Souza."  # 'о' cirílico em "nome"
    achados = reconhecer_nomes(texto, usar_ner=False)
    assert [e.texto for e in achados] == ["Maria Souza"]


def test_texto_normal_segue_igual():
    assert [e.texto for e in reconhecer_nomes("Meu nome é Maria Souza.", usar_ner=False)] == ["Maria Souza"]
