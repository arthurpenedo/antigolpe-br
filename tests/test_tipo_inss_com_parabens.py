import pytest

from antigolpe import analisar


@pytest.mark.parametrize("texto", [
    "Parabéns! Você ganhou o valor de INSS a receber. Pague a taxa de R$ 150 para liberar.",
    "Parabéns, seu consignado foi aprovado! Deposite R$ 200 de seguro para liberar.",
    "Valor de INSS a receber! Pague a taxa de R$ 150 para liberar.",
])
def test_inss_que_pede_taxa_e_falso_pagamento_mesmo_com_parabens(texto):
    r = analisar(texto)
    assert r.veredito == "golpe provável"
    assert r.tipo == "falso_pagamento"


def test_premio_sem_inss_continua_premio():
    r = analisar("Você foi sorteado! Pague a taxa de resgate.")
    assert r.tipo == "premio"
