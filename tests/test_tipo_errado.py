import pytest

from antigolpe.detector import analisar
from antigolpe.links import extrair
from antigolpe.texto import minusculo_sem_acento, tokens


@pytest.mark.parametrize("funcao", [minusculo_sem_acento, tokens, extrair, analisar])
@pytest.mark.parametrize("valor", [None, 5, b"oi"])
def test_entradas_de_texto_recusam_tipo_errado(funcao, valor):
    with pytest.raises(TypeError, match="texto deve ser texto"):
        funcao(valor)
