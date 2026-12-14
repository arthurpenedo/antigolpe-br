import json

import pytest

from antigolpe.avaliacao import comparar, ler_jsonl, metricas, separar_por_grupo
from antigolpe.dados import gerar


def test_metricas_contam_acertos_e_erros():
    # 2 golpes (1 pego), 2 legítimas (1 falso alarme)
    m = metricas([1, 1, 0, 0], [1, 0, 1, 0])
    assert m["precisao"] == 0.5 and m["recall"] == 0.5 and m["f1"] == 0.5
    assert m["falso_alarme"] == 0.5 and m["acuracia"] == 0.5 and m["n"] == 4


def test_metricas_sem_nenhum_positivo_nao_divide_por_zero():
    m = metricas([0, 0], [0, 0])
    assert m["precisao"] == 0.0 and m["recall"] == 0.0 and m["f1"] == 0.0
    assert m["falso_alarme"] == 0.0 and m["acuracia"] == 1.0


def test_metricas_recusa_tamanhos_diferentes_e_lista_vazia():
    with pytest.raises(ValueError, match="tamanhos diferentes"):
        metricas([1, 0, 1], [1, 0])
    with pytest.raises(ValueError, match="sem exemplos"):
        metricas([], [])


def test_separar_por_grupo_nunca_mistura_grupos():
    linhas = gerar(n_por_modelo=3)
    treino, teste = separar_por_grupo(linhas)
    assert treino and teste
    assert not {x["grupo"] for x in treino} & {x["grupo"] for x in teste}
    assert len(treino) + len(teste) == len(linhas)
    # cada rótulo aparece nos dois lados
    assert {x["golpe"] for x in teste} == {0, 1}


def test_separar_por_grupo_e_reprodutivel():
    linhas = gerar(n_por_modelo=3)
    assert separar_por_grupo(linhas, semente=3) == separar_por_grupo(linhas, semente=3)


def test_ler_jsonl_ignora_linhas_em_branco(tmp_path):
    arq = tmp_path / "x.jsonl"
    arq.write_text(json.dumps({"a": 1}) + "\n\n" + json.dumps({"a": 2}) + "\n", encoding="utf-8")
    assert ler_jsonl(arq) == [{"a": 1}, {"a": 2}]


def test_ler_jsonl_com_linha_quebrada_diz_arquivo_e_linha(tmp_path):
    arq = tmp_path / "ruim.jsonl"
    arq.write_text('{"a": 1}\n\nnão é json\n', encoding="utf-8")
    with pytest.raises(ValueError, match=r"ruim\.jsonl linha 3"):
        ler_jsonl(arq)


def test_comparar_devolve_quatro_abordagens_e_lista_erros():
    linhas = [
        {"texto": "Faça um pix urgente agora ou sua conta será bloqueada, clique em http://banco-seguro.xyz/x",
         "golpe": 1},
        {"texto": "Oi, vamos almoçar amanhã?", "golpe": 1},  # rótulo errado de propósito: vira erro
    ]
    saida, erros = comparar(linhas, None)
    assert {"so_regras", "so_modelo", "combinado_alerta", "combinado_golpe_provavel"} <= set(saida)
    assert saida["combinado_alerta"]["n"] == 2
    assert any(e["texto"].startswith("Oi, vamos") and e["esperado"] == "golpe" for e in erros)


def test_comparar_so_calcula_tipo_correto_quando_todos_os_golpes_tem_tipo():
    golpe = "Faça um pix urgente agora ou sua conta será bloqueada, clique em http://banco-seguro.xyz/x"
    sem_tipo, _ = comparar([{"texto": golpe, "golpe": 1}], None)
    assert "tipo_correto" not in sem_tipo
    com_tipo, _ = comparar([{"texto": golpe, "golpe": 1, "tipo": "tipo-inexistente"}], None)
    assert com_tipo["tipo_correto"] == 0.0


@pytest.mark.slow  # treina o modelo com scikit-learn (11 s); pule com -m "not slow"
def test_avaliar_gera_relatorio_completo_e_grava_json(tmp_path):
    from antigolpe.avaliacao import avaliar

    destino = tmp_path / "metricas.json"
    rel, modelo = avaliar(destino)
    assert {"sintetico", "grupos_nao_vistos", "manual", "cego", "ms_por_mensagem"} <= set(rel)
    assert rel["termos_no_modelo"] == len(modelo["vocab"]) > 0
    assert json.loads(destino.read_text(encoding="utf-8")) == rel


def test_ler_jsonl_com_bom_le_a_primeira_linha(tmp_path):
    arquivo = tmp_path / "manual.jsonl"
    arquivo.write_text('{"texto": "oi", "golpe": 0}\n{"texto": "pix", "golpe": 1}\n', encoding="utf-8-sig")
    assert [i["texto"] for i in ler_jsonl(arquivo)] == ["oi", "pix"]
