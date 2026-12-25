from lgpd_guard import Detector


def _tipos(texto):
    return [e.tipo for e in Detector().detectar(texto)]


def test_chave_pix_de_celular_e_telefone():
    assert _tipos("chave pix: 11912345678") == ["TELEFONE"]


def test_numero_sem_contexto_continua_ignorado():
    assert _tipos("protocolo 11912345678") == []
