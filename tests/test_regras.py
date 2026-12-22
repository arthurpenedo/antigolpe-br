from antigolpe.regras import PROTECOES, REGRAS, encontrar, para_json
from antigolpe.texto import minusculo_sem_acento, tokens


def ids(texto):
    return {s.regra.id for s in encontrar(minusculo_sem_acento(texto), texto)}


def test_normalizacao_preserva_comprimento():
    t = "Atenção: AÇÃO não autorizada! 🚨"
    assert len(minusculo_sem_acento(t)) == len(t)
    assert minusculo_sem_acento("ÇÃO") == "cao"


def test_tokens():
    assert tokens("Pague R$ 39,90 em bit.ly/x") == ["pague", "reais", "num", "num", "em", "linkurl"]


def test_inss_com_taxa_de_liberacao_e_falso_pagamento_e_nao_premio():
    from antigolpe import analisar

    assert analisar("Beneficio do INSS liberado. Pague a taxa de liberacao de R$ 80").tipo == "falso_pagamento"
    assert analisar("Seu consignado foi liberado, taxa de liberacao de R$ 50").tipo == "falso_pagamento"


def test_golpe_de_inss_e_consignado_pede_taxa():
    assert "beneficio_pagar_taxa" in ids("Seu empréstimo consignado foi aprovado. Deposite R$ 200 de seguro.")
    assert "beneficio_pagar_taxa" in ids("Valor de INSS a receber. Pague a taxa de R$ 150 para liberar o saque.")
    assert "beneficio_pagar_taxa" in ids("Valor de INSS a receber! Pague a taxa de R$ 150 para liberar.")
    assert "beneficio_pagar_taxa" not in ids("Seu benefício do INSS foi depositado hoje!")
    assert "beneficio_pagar_taxa" not in ids("Você é do INSS? Pague a conta de luz hoje.")
    assert "beneficio_pagar_taxa" not in ids("Seu benefício do INSS foi depositado hoje.")
    assert "beneficio_pagar_taxa" not in ids("Consignado com taxa de juros a partir de 1,5% ao mês.")


def test_sinais_classicos():
    assert "pede_codigo" in ids("Me informe o código que chegou por SMS")
    assert "conta_segura" in ids("Vamos transferir seu saldo para uma conta segura")
    assert "numero_novo" in ids("Oi mãe, troquei de número")
    assert "acesso_remoto" in ids("Instale o AnyDesk por favor")
    assert "taxa_entrega" in ids("Sua encomenda está retida, pague a taxa de importação")
    assert "deposito_para_ganhar" in ids("Faça um depósito para liberar seus ganhos")


def test_aviso_legitimo_e_protecao():
    achados = ids("Seu código é 123456. Não compartilhe este código com ninguém.")
    assert "aviso_nao_compartilhe" in achados
    assert "pede_codigo" not in achados


def test_trecho_vem_do_texto_original():
    texto = "URGENTE: sua conta será BLOQUEADA"
    s = next(x for x in encontrar(minusculo_sem_acento(texto), texto) if x.regra.id == "ameaca_bloqueio")
    assert s.trecho == "será BLOQUEADA"


def test_regras_bem_formadas():
    vistos = set()
    for r in REGRAS + PROTECOES:
        assert 0 < r.peso <= 1 and r.explicacao and r.id not in vistos
        assert "(?<" not in r.padrao and "(?P" not in r.padrao  # compatível com JavaScript
        vistos.add(r.id)
    assert len(para_json()["regras"]) == len(REGRAS)
