import httpx
from fastapi.testclient import TestClient

from lgpd_guard import proxy
from lgpd_guard.proxy import Sessoes, criar_app


def test_sessao_expirada_ganha_cofre_novo(monkeypatch):
    s = Sessoes(ttl_segundos=10)
    agora = [1000.0]
    monkeypatch.setattr(proxy.time, "time", lambda: agora[0])
    primeiro = s.cofre("a")
    assert s.cofre("a") is primeiro
    agora[0] += 11
    assert s.cofre("a") is not primeiro


def test_sessoes_descarta_a_mais_antiga_acima_do_maximo():
    s = Sessoes(maximo=2)
    a = s.cofre("a")
    s.cofre("b")
    s.cofre("c")  # estoura o máximo: "a" sai
    assert s.cofre("a") is not a
    assert len(s._dados) == 2


def test_messages_invalido_devolve_400():
    app = criar_app(upstream="http://x/v1", usar_ner=False, transporte=httpx.MockTransport(lambda r: None))
    r = TestClient(app).post("/v1/chat/completions", json={"messages": "oi"})
    assert r.status_code == 400
    assert "messages" in r.json()["detail"]


def test_provedor_fora_do_ar_devolve_502():
    def cai(request):
        raise httpx.ConnectError("sem rede")

    app = criar_app(upstream="http://x/v1", usar_ner=False, transporte=httpx.MockTransport(cai))
    r = TestClient(app).post("/v1/chat/completions", json={"messages": [{"role": "user", "content": "oi"}]})
    assert r.status_code == 502
    assert "ConnectError" in r.json()["detail"]


def test_variavel_de_ambiente_desliga_o_ner(monkeypatch):
    usados = []

    class DetectorFalso(proxy.Detector):
        def __init__(self, usar_ner=True):
            usados.append(usar_ner)
            super().__init__(usar_ner=False)

    monkeypatch.setattr(proxy, "Detector", DetectorFalso)
    monkeypatch.setenv("LGPD_GUARD_SEM_NER", "1")
    criar_app(upstream="http://x/v1")
    monkeypatch.delenv("LGPD_GUARD_SEM_NER")
    criar_app(upstream="http://x/v1")
    criar_app(upstream="http://x/v1", usar_ner=False)  # o argumento explícito vale mais que o ambiente
    assert usados == [False, True, False]
