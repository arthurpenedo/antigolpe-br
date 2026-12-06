import json

import pytest

from antigolpe.treino import salvar, termos_mais_fortes

MODELO = {"vocab": {"pix": 0, "urgente": 1, "almoço": 2}, "coef": [1.5, 2.0, -1.0]}


def test_termos_mais_fortes_separa_golpe_e_legitima():
    golpe, legitima = termos_mais_fortes(MODELO, n=2)
    assert [t for t, _ in golpe] == ["urgente", "pix"]
    assert [t for t, _ in legitima] == ["almoço", "pix"]


def test_salvar_grava_o_mesmo_json_em_varios_caminhos(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    salvar(MODELO, a, b)
    assert json.loads(a.read_text(encoding="utf-8")) == MODELO
    assert a.read_text(encoding="utf-8") == b.read_text(encoding="utf-8")
    assert " " not in a.read_text(encoding="utf-8").replace("almoço", "")  # separadores compactos


@pytest.mark.slow
def test_treinar_gera_vocabulario_e_pesos_alinhados():
    pytest.importorskip("sklearn")
    from antigolpe.treino import treinar

    textos = ["pix urgente agora", "pix urgente hoje", "boleto urgente agora", "boleto urgente hoje",
              "vamos almoçar amanhã", "vamos almoçar hoje"]
    m = treinar(textos, [1, 1, 1, 1, 0, 0], ["pix", "pix", "boleto", "boleto", None, None])
    assert len(m["coef"]) == len(m["idf"]) == len(m["vocab"])
    assert m["tipos"] == ["boleto", "pix"]
