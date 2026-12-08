import pytest

from lgpd_guard.reconhecedores import reconhecer


@pytest.mark.parametrize("valor", [None, 123, b"cpf 529.982.247-25"])
def test_reconhecer_com_tipo_errado_devolve_lista_vazia(valor):
    assert reconhecer(valor) == []
