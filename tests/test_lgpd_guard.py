import itertools

import pytest

from lgpd_guard import Cofre, Detector, Entidade, Pseudonimizador
from lgpd_guard import validadores as v
from lgpd_guard.avaliacao import avaliar, carregar, sistema_lgpd_guard
from lgpd_guard.cli import main

det = Detector(usar_ner=False)  # testes rodam sem depender do spaCy


def tipos(texto: str) -> list[tuple[str, str]]:
    return [(e.tipo, e.texto) for e in det.detectar(texto)]


# ---------------------------------------------------------------- validadores

@pytest.mark.parametrize("cpf", ["529.982.247-25", "52998224725", "111.444.777-35"])
def test_cpf_valido(cpf):
    assert v.cpf_valido(cpf)


@pytest.mark.parametrize("cpf", ["529.982.247-26", "111.111.111-11", "123"])
def test_cpf_invalido(cpf):
    assert not v.cpf_valido(cpf)


def test_cnpj_e_luhn():
    assert v.cnpj_valido("11.222.333/0001-81")
    assert not v.cnpj_valido("11.222.333/0001-82")
    assert v.luhn_valido("4111 1111 1111 1111")
    assert not v.luhn_valido("4111 1111 1111 1112")


def test_cnpj_repetido_e_luhn_fora_do_tamanho_sao_rejeitados():
    assert not v.cnpj_valido("00.000.000/0000-00")  # passa na conta dos dígitos, mas não é emitido
    assert not v.cnpj_valido("11.222.333/0001")
    assert not v.luhn_valido("0000 0000 0000 0000")
    assert not v.luhn_valido("4111 1111 1111")  # 12 dígitos: menos que o mínimo de um cartão


@pytest.mark.parametrize("ddd,esperado", [("11", True), ("85", True), ("99", True), ("10", False), ("20", False), ("1a", False), ("", False), ("²", False), ("١١", False)])
def test_ddd_valido(ddd, esperado):
    assert v.ddd_valido(ddd) is esperado


# ---------------------------------------------------------------- detecção

def test_detecta_os_documentos_brasileiros():
    achados = dict(tipos(
        "CPF 529.982.247-25, CNPJ 11.222.333/0001-81, cartão 4111 1111 1111 1111, "
        "RG 12.345.678-9, CEP 01310-100, placa ABC1D23, e-mail ana@exemplo.com.br"))
    assert set(achados) == {"CPF", "CNPJ", "CARTAO", "RG", "CEP", "PLACA", "EMAIL"}


def test_numero_parecido_com_cpf_nao_e_marcado():
    assert tipos("O protocolo do chamado é 12345678901 e o valor R$ 1.500,00.") == []


def test_onze_digitos_soltos_so_viram_telefone_com_contexto():
    assert tipos("Protocolo 22948662836.") == []
    assert tipos("Pode me ligar no 22948662836?") == [("TELEFONE", "22948662836")]


def test_telefone_com_mais_55_nao_vira_cartao():
    assert tipos("Celular: +55 19 99815-5786") == [("TELEFONE", "+55 19 99815-5786")]


def test_rg_e_nascimento_exigem_contexto():
    assert tipos("O código é 12.345.678-9 e vence em 12/03/2027.") == []
    assert ("RG", "12.345.678-9") in tipos("Meu RG é 12.345.678-9")
    assert ("DATA_NASCIMENTO", "12/03/1988") in tipos("Nasci em 12/03/1988")


def test_pis_exige_contexto_e_digito_verificador():
    assert ("PIS", "123.45678.90-0") in tipos("Meu PIS é 123.45678.90-0")
    assert ("PIS", "12345678900") in tipos("NIS 12345678900")
    assert tipos("Pedido 123.45678.90-0 enviado") == []  # sem contexto
    assert tipos("Meu PIS é 123.45678.90-1") == []  # dígito verificador errado


def test_cnh_exige_contexto_e_digitos_verificadores():
    assert ("CNH", "12345678900") in tipos("Minha CNH é 12345678900")
    assert ("CNH", "12345678900") in tipos("Habilitação: 12345678900")
    assert tipos("Protocolo 12345678900 aberto") == []  # sem contexto
    assert tipos("Minha CNH é 12345678901") == []  # dígitos verificadores errados


def test_titulo_de_eleitor_exige_contexto_uf_e_digitos_verificadores():
    assert ("TITULO_ELEITOR", "123456780191") in tipos("Título de eleitor: 123456780191")
    assert ("TITULO_ELEITOR", "1234 5678 0191") in tipos("Meu título de eleitor é 1234 5678 0191")
    assert tipos("Protocolo 123456780191 aberto") == []  # sem contexto
    assert tipos("Título de eleitor: 123456780192") == []  # dígito verificador errado
    assert tipos("Título de eleitor: 123456782991") == []  # UF 29 não existe


@pytest.mark.parametrize("data,esperado", [
    ("12/03/1988", True), ("29/02/2000", True), ("29/02/1900", False),
    ("31/02/1990", False), ("00/05/1990", False), ("15/13/1990", False), ("1/2/1990", True),
])
def test_data_valida(data, esperado):
    assert v.data_valida(data) is esperado


def test_nascimento_com_data_impossivel_nao_e_detectado():
    assert tipos("Nasci em 31/02/1990") == []
    assert ("DATA_NASCIMENTO", "29/02/2000") in tipos("Nasci em 29/02/2000")


def test_nome_por_gatilho_respeita_maiusculas():
    assert tipos("Meu nome é Ana Paula Souza e preciso de ajuda") == [("NOME", "Ana Paula Souza")]
    assert tipos("Atenciosamente, Bruno Lima") == [("NOME", "Bruno Lima")]
    assert tipos("meu nome é ana e preciso de ajuda") == []  # minúsculas ficam para o NER


def test_banco_e_cidade_nao_sao_pessoas():
    assert tipos("Sou cliente do Banco do Brasil em São Paulo.") == []


def test_sem_sobreposicao():
    entidades = det.detectar("Cliente: Maria Souza, CPF 52998224725, fone (11) 98765-4321")
    for a, b in itertools.pairwise(entidades):
        assert not a.sobrepoe(b)


def test_tipo_desconhecido():
    with pytest.raises(ValueError):
        Detector(tipos=["SENHA"])
    with pytest.raises(ValueError):
        Entidade(0, 3, "SENHA", "abc")


# ---------------------------------------------------------------- pseudonimização

def test_ida_e_volta_preserva_o_texto():
    p = Pseudonimizador(det)
    texto = "Meu nome é Ana Lima, CPF 529.982.247-25, e-mail ana@exemplo.com."
    r = p.anonimizar(texto)
    assert "529.982" not in r.texto and "Ana Lima" not in r.texto and "<CPF_1>" in r.texto
    assert p.restaurar(r.texto, r.cofre) == texto


def test_mesmo_valor_mesmo_marcador_mesmo_formatado_diferente():
    r = Pseudonimizador(det).anonimizar("CPF 529.982.247-25 ou 52998224725? O outro é 111.444.777-35")
    assert r.texto.count("<CPF_1>") == 2 and "<CPF_2>" in r.texto


def test_cofre_compartilhado_entre_mensagens():
    p, cofre = Pseudonimizador(det), Cofre()
    p.anonimizar("Meu CPF é 529.982.247-25", cofre)
    segunda = p.anonimizar("Confirma o CPF 52998224725?", cofre)
    assert "<CPF_1>" in segunda.texto and len(cofre) == 1


def test_restaurar_resposta_do_llm_e_ignorar_marcador_inventado():
    p = Pseudonimizador(det)
    r = p.anonimizar("Meu CPF é 529.982.247-25")
    resposta = "Encontrei o cadastro <CPF_1>. Já o <CPF_9> não existe."
    assert p.restaurar(resposta, r.cofre) == "Encontrei o cadastro 529.982.247-25. Já o <CPF_9> não existe."


def test_mascara_para_logs():
    assert Pseudonimizador(det).mascarar("CPF 529.982.247-25") == "CPF [CPF ***25]"


# ---------------------------------------------------------------- benchmark e CLI

def test_benchmark_regras_no_conjunto_de_desenvolvimento():
    r = avaliar("regras", sistema_lgpd_guard(False), carregar("dados/teste.jsonl"))
    assert r.geral.precisao >= 0.99
    for tipo in ("CPF", "CNPJ", "CARTAO", "EMAIL", "PIX_ALEATORIA"):
        assert r.por_tipo[tipo].f1 == 1.0
    assert r.textos_limpos_marcados == 0


def test_cli_anonimizar(capsys):
    assert main(["anonimizar", "--sem-ner", "Meu CPF é 529.982.247-25"]) == 0
    assert capsys.readouterr().out.strip() == "Meu CPF é <CPF_1>"


def test_cli_anonimizar_mascarar_mostrar_e_stdin(capsys, monkeypatch):
    import io

    assert main(["anonimizar", "--sem-ner", "--mascarar", "CPF 529.982.247-25"]) == 0
    mascarado = capsys.readouterr().out
    assert "529.982.247-25" not in mascarado

    monkeypatch.setattr("sys.stdin", io.StringIO("Meu CPF é 529.982.247-25"))
    assert main(["anonimizar", "--sem-ner", "--mostrar", "-"]) == 0
    saida = capsys.readouterr()
    assert saida.out.strip() == "Meu CPF é <CPF_1>"
    assert "CPF" in saida.err and "529.982.247-25" in saida.err  # --mostrar lista as entidades em stderr


def test_anonimizar_stdin_com_bom_nao_leva_o_bom_para_a_saida(monkeypatch, capsys):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("﻿Meu CPF é 529.982.247-25"))
    assert main(["anonimizar", "--sem-ner", "-"]) == 0
    assert capsys.readouterr().out.strip() == "Meu CPF é <CPF_1>"


def test_anonimizar_stdin_fora_de_utf8_da_erro_claro(monkeypatch, capsys):
    import io

    latin1 = "Meu CPF é 529.982.247-25".encode("latin-1")
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(latin1), encoding="utf-8"))
    assert main(["anonimizar", "--sem-ner", "-"]) == 2
    saida = capsys.readouterr()
    assert "não está em UTF-8" in saida.err and saida.out == ""


@pytest.mark.parametrize("entrada", ["", "\n", "   "])
def test_cli_anonimizar_stdin_vazio_ou_so_espaco_nao_quebra(capsys, monkeypatch, entrada):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO(entrada))
    assert main(["anonimizar", "--sem-ner", "--mostrar", "-"]) == 0
    saida = capsys.readouterr()
    assert saida.out.strip() == "" and saida.err == ""  # nada a anonimizar, nada listado


def test_cli_proxy_sobe_uvicorn_com_os_argumentos(monkeypatch, capsys):
    import uvicorn

    chamado = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: chamado.update(kw, app=app))
    assert main(["proxy", "--sem-ner", "--porta", "9001", "--upstream", "http://x/v1"]) == 0
    assert chamado["port"] == 9001 and chamado["host"] == "127.0.0.1" and chamado["app"] is not None
    assert "http://x/v1" in capsys.readouterr().out


def test_cli_benchmark_gera_relatorio(tmp_path):
    saida = tmp_path / "index.html"
    assert main(["benchmark", "--sem-presidio", "--html", str(saida), "--json", str(tmp_path / "r.json")]) == 0
    assert "Conjunto de desafio" in saida.read_text(encoding="utf-8")


def test_cli_benchmark_json_cria_a_pasta_de_destino(tmp_path):
    saida = tmp_path / "novo" / "sub" / "r.json"
    assert main(["benchmark", "--sem-presidio", "--json", str(saida)]) == 0
    assert saida.is_file()


def test_cli_benchmark_sem_conjuntos_avisa_e_falha(tmp_path, capsys):
    ausente = str(tmp_path / "nao-existe.jsonl")
    assert main(["benchmark", "--sem-presidio", "--dev", ausente, "--desafio", ausente]) == 2
    assert "nenhum conjunto rotulado" in capsys.readouterr().err


@pytest.mark.parametrize("conteudo", ["{nao e json\n", "[1, 2]\n", '{"id": 1}\n', "[" * 5000 + "\n"])
def test_cli_benchmark_com_jsonl_ruim_sai_com_2_e_cita_a_linha(tmp_path, capsys, conteudo):
    ruim = tmp_path / "ruim.jsonl"
    ruim.write_text(conteudo, encoding="utf-8")
    assert main(["benchmark", "--sem-presidio", "--dev", str(ruim)]) == 2
    assert "linha 1" in capsys.readouterr().err


# ---------------------------------------------------------------- avaliação (placar)

def test_placar_sem_nada_nao_divide_por_zero():
    from lgpd_guard.avaliacao import Placar

    p = Placar()
    assert (p.precisao, p.cobertura, p.f1) == (0.0, 0.0, 0.0)
    p = Placar(vp=3, fp=1, fn=3)
    assert p.precisao == 0.75 and p.cobertura == 0.5
    assert p.to_dict()["f1"] == 0.6


def test_avaliar_conta_acertos_falsos_alarmes_e_texto_limpo():
    exemplos = [
        {"id": "a", "texto": "CPF 52998224725 ok", "entidades": [[4, 15, "CPF"]]},
        {"id": "b", "texto": "nada aqui", "entidades": []},
        {"id": "c", "texto": "fone 11999990000", "entidades": [[5, 16, "TELEFONE"]]},
    ]
    previsto = {
        "CPF 52998224725 ok": [(4, 15, "CPF")],
        "nada aqui": [(0, 4, "NOME")],  # falso alarme em texto limpo
        "fone 11999990000": [],  # não detectado
    }
    r = avaliar("falso", lambda texto: previsto[texto], exemplos)
    assert (r.geral.vp, r.geral.fp, r.geral.fn) == (1, 1, 1)
    assert (r.textos_limpos, r.textos_limpos_marcados) == (1, 1)
    assert {e["erro"] for e in r.erros} == {"não detectado", "falso alarme"}
    assert r.to_dict()["falsos_alarmes_em_textos_limpos"] == "1/1"


def test_avaliar_tipo_errado_nao_conta_como_acerto_mas_conta_na_protecao():
    exemplos = [{"id": "a", "texto": "12345678901", "entidades": [[0, 11, "CPF"]]}]
    r = avaliar("falso", lambda t: [(0, 11, "TELEFONE")], exemplos)
    assert (r.geral.vp, r.geral.fn, r.geral.fp) == (0, 1, 1)
    assert (r.protecao.vp, r.protecao.fn, r.protecao.fp) == (1, 0, 0)


def test_relatorio_html_escapa_texto_vindo_dos_dados():
    from lgpd_guard import relatorio

    perigoso = "<script>alert(1)</script>"
    exemplos = [{"id": "a", "texto": "CPF 52998224725", "entidades": [[4, 15, "CPF"]]}]
    av = avaliar(perigoso, lambda t: [(4, 15, "CPF")], exemplos).to_dict()
    pagina = relatorio.gerar({"<b>conjunto</b>": {perigoso: av}}, exemplo=(perigoso, perigoso + " <CPF_1>"))
    assert "<script>alert" not in pagina and "<b>conjunto" not in pagina
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in pagina
    assert "<mark>&lt;CPF_1&gt;</mark>" in pagina  # só o marcador legítimo vira destaque


def test_cli_benchmark_segue_sem_ner_e_sem_presidio(monkeypatch, capsys, tmp_path):
    from lgpd_guard import avaliacao

    monkeypatch.setattr(Detector, "ner_ativo", property(lambda self: False))

    def quebra():
        raise ImportError("sem presidio")

    monkeypatch.setattr(avaliacao, "sistema_presidio", quebra)
    inexistente = tmp_path / "nao-existe.jsonl"
    assert main(["benchmark", "--dev", "dados/teste.jsonl", "--desafio", str(inexistente)]) == 0
    saida = capsys.readouterr()
    assert "pulando 'regras + NER'" in saida.err
    assert "Presidio indisponível (ImportError)" in saida.err
    assert "Conjunto de desenvolvimento" in saida.out
    assert "Conjunto de desafio" not in saida.out


def test_carregar_aceita_bom_e_linhas_em_branco(tmp_path):
    arq = tmp_path / "d.jsonl"
    arq.write_text('{"id": 1, "texto": "a", "entidades": []}\n\n{"id": 2, "texto": "b", "entidades": []}\n',
                   encoding="utf-8-sig")
    assert [d["texto"] for d in carregar(arq)] == ["a", "b"]


@pytest.mark.parametrize("linha", [
    '{"id": 1, "texto": 5, "entidades": []}',
    '{"id": 1, "texto": "a", "entidades": "CPF"}',
    '{"id": 1, "texto": "a", "entidades": [5]}',
    '{"id": 1, "texto": "a", "entidades": [[0, 1]]}',
    '{"id": 1, "texto": "a", "entidades": [["0", 1, "CPF"]]}',
])
def test_carregar_com_tipo_errado_da_erro_com_a_linha(tmp_path, linha):
    arq = tmp_path / "d.jsonl"
    arq.write_text(linha + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="linha 1"):
        carregar(arq)


def test_detector_com_lista_de_tipos_vazia_e_erro():
    with pytest.raises(ValueError, match="tipos vazio"):
        Detector(tipos=[], usar_ner=False)
    assert Detector(tipos=None, usar_ner=False).tipos  # None continua sendo "todos"


def test_cli_proxy_porta_invalida_devolve_2(capsys):
    for porta in ("0", "70000", "-5"):
        assert main(["proxy", "--sem-ner", "--porta", porta]) == 2
        assert "--porta" in capsys.readouterr().err


def test_cli_benchmark_com_json_ou_html_em_pasta_devolve_2(tmp_path, capsys):
    assert main(["benchmark", "--sem-presidio", "--json", str(tmp_path)]) == 2
    assert "é uma pasta" in capsys.readouterr().err
    assert main(["benchmark", "--sem-presidio", "--html", str(tmp_path)]) == 2
    assert "é uma pasta" in capsys.readouterr().err


def test_cli_benchmark_com_pasta_ou_arquivo_vazio_como_conjunto_devolve_2(tmp_path, capsys):
    vazio = tmp_path / "vazio.jsonl"
    vazio.write_text("")
    for conjunto in (tmp_path, vazio):
        assert main(["benchmark", "--sem-presidio", "--dev", str(conjunto), "--desafio", str(conjunto)]) == 2
    assert "nenhum conjunto rotulado" in capsys.readouterr().err
