from lgpd_guard.cli import main


def test_benchmark_com_json_ou_html_dentro_de_um_arquivo_devolve_2_antes_de_rodar(tmp_path, capsys):
    arquivo = tmp_path / "arq.txt"
    arquivo.write_text("x", encoding="utf-8")
    for opcao in ("--json", "--html"):
        assert main(["benchmark", "--sem-presidio", opcao, str(arquivo / "r.out")]) == 2
        assert "passa por um arquivo" in capsys.readouterr().err
