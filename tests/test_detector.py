import json
from pathlib import Path

from antigolpe import analisar
from antigolpe.dados import gerar
from antigolpe.detector import carregar_modelo, prob_modelo

RAIZ = Path(__file__).resolve().parents[1]


def test_golpes_tipicos():
    r = analisar("Aqui é da central de segurança do banco. Para cancelar a compra suspeita, me passe o código do SMS.")
    assert r.veredito == "golpe provável" and r.tipo == "falsa_central"
    r = analisar("Oi mãe, troquei de número, salva esse. Faz um pix de 900 pra mim? É urgente")
    assert r.golpe and r.tipo == "falso_parente"
    r = analisar("Correios: encomenda retida. Pague a taxa em correios-rastreio.xyz")
    assert r.golpe and r.tipo == "taxa_entrega" and r.links


def test_mensagens_legitimas():
    for t in ["Nubank: seu código é 482913. Não compartilhe com ninguém.", "Bora ver o jogo hoje?",
              "Seu pedido foi entregue. Esperamos que goste!"]:
        assert analisar(t).veredito == "sem sinais fortes", t


def test_resultado_serializavel():
    d = analisar("Clique no link bit.ly/x para atualizar seus dados").para_dict()
    json.dumps(d, ensure_ascii=False)
    assert 0 <= d["risco"] <= 1 and d["orientacao"]


def test_modelo_empacotado_e_igual_ao_da_demo():
    assert carregar_modelo() == json.loads((RAIZ / "docs" / "modelo.json").read_text(encoding="utf-8"))
    assert 0 < prob_modelo("faz um pix urgente") < 1


def test_gerador_reprodutivel_e_balanceado():
    a, b = gerar(5, semente=1), gerar(5, semente=1)
    assert a == b
    golpes = sum(x["golpe"] for x in a)
    assert 0.3 < golpes / len(a) < 0.7
    assert all(x["tipo"] for x in a if x["golpe"])
