"""Avaliação honesta em duas frentes.

1. Sintético com grupos separados: 25% dos modelos de frase ficam de fora do treino. Mede se o
   detector generaliza para frases que nunca viu (e não só para variações das mesmas).
2. Conjunto escrito à mão (data/manual.jsonl): mensagens com redação diferente dos modelos de frase,
   incluindo casos difíceis (família pedindo Pix de verdade, banco mandando código legítimo).
   Foi usado para ajustar regras e modelos de frase (é o conjunto de desenvolvimento).
3. Conjunto cego (data/cego.jsonl): escrito antes de qualquer ajuste e nunca usado para ajustar nada.
   É o número que vale.

Compara três abordagens: só regras, só modelo e as duas juntas.
"""

from __future__ import annotations

import json
import random
import time
from pathlib import Path

from .dados import gerar
from .detector import LIMIAR_GOLPE, LIMIAR_SUSPEITO, analisar
from .treino import treinar

RAIZ = Path(__file__).resolve().parents[2]


def ler_jsonl(caminho: str | Path) -> list[dict]:
    itens = []
    with Path(caminho).open(encoding="utf-8-sig") as f:
        for n, linha in enumerate(f, 1):
            if not linha.strip():
                continue
            try:
                itens.append(json.loads(linha))
            except json.JSONDecodeError as e:  # diz o arquivo e a linha em vez de um erro solto
                raise ValueError(f"{Path(caminho).name} linha {n}: JSON inválido ({e.msg})") from e
    return itens


def metricas(rotulos: list[int], preditos: list[int]) -> dict:
    if len(rotulos) != len(preditos):  # zip cortaria em silêncio e as métricas sairiam erradas
        raise ValueError(f"rótulos ({len(rotulos)}) e predições ({len(preditos)}) têm tamanhos diferentes")
    if not rotulos:
        raise ValueError("sem exemplos para avaliar")
    pares = list(zip(rotulos, preditos, strict=True))
    vp = sum(1 for r, p in pares if r and p)
    fp = sum(1 for r, p in pares if not r and p)
    fn = sum(1 for r, p in pares if r and not p)
    vn = sum(1 for r, p in pares if not r and not p)
    precisao = vp / (vp + fp) if vp + fp else 0.0
    recall = vp / (vp + fn) if vp + fn else 0.0
    f1 = 2 * precisao * recall / (precisao + recall) if precisao + recall else 0.0
    return {"precisao": round(precisao, 3), "recall": round(recall, 3), "f1": round(f1, 3),
            "falso_alarme": round(fp / (fp + vn), 3) if fp + vn else 0.0,
            "acuracia": round((vp + vn) / len(rotulos), 3), "n": len(rotulos)}


def comparar(linhas: list[dict], modelo: dict) -> tuple[dict, list[dict]]:
    rot = [x["golpe"] for x in linhas]
    res = [analisar(x["texto"], modelo) for x in linhas]
    abordagens = {
        "so_regras": [int(r.p_regras >= 0.5) for r in res],
        "so_modelo": [int(r.p_modelo >= 0.5) for r in res],
        "combinado_alerta": [int(r.risco >= LIMIAR_SUSPEITO) for r in res],
        "combinado_golpe_provavel": [int(r.risco >= LIMIAR_GOLPE) for r in res],
    }
    saida = {nome: metricas(rot, pred) for nome, pred in abordagens.items()}
    golpes_alerta = [(x, r) for x, r in zip(linhas, res, strict=True) if x["golpe"] and r.risco >= LIMIAR_SUSPEITO]
    if golpes_alerta and all("tipo" in x for x, _ in golpes_alerta):
        certos = sum(1 for x, r in golpes_alerta if r.tipo == x["tipo"])
        saida["tipo_correto"] = round(certos / len(golpes_alerta), 3)
    erros = [{"texto": x["texto"], "esperado": "golpe" if x["golpe"] else "legítima",
              "risco": round(r.risco, 3), "veredito": r.veredito}
             for x, r, p in zip(linhas, res, abordagens["combinado_alerta"], strict=True) if p != x["golpe"]]
    return saida, erros


def separar_por_grupo(linhas: list[dict], frac_teste: float = 0.25, semente: int = 7):
    r = random.Random(semente)
    teste: set[str] = set()
    for rotulo in (0, 1):
        grupos = sorted({x["grupo"] for x in linhas if x["golpe"] == rotulo})
        r.shuffle(grupos)
        teste.update(grupos[: max(1, round(len(grupos) * frac_teste))])
    return [x for x in linhas if x["grupo"] not in teste], [x for x in linhas if x["grupo"] in teste]


def avaliar(saida: str | Path | None = None) -> tuple[dict, dict]:
    sint = gerar()
    treino, teste = separar_por_grupo(sint)
    m_parcial = treinar([x["texto"] for x in treino], [x["golpe"] for x in treino], [x["tipo"] for x in treino])
    res_grupos, _ = comparar(teste, m_parcial)

    m_final = treinar([x["texto"] for x in sint], [x["golpe"] for x in sint], [x["tipo"] for x in sint])
    manual = ler_jsonl(RAIZ / "data" / "manual.jsonl")
    res_manual, erros = comparar(manual, m_final)
    cego = ler_jsonl(RAIZ / "data" / "cego.jsonl")
    res_cego, erros_cego = comparar(cego, m_final)

    inicio = time.perf_counter()
    for x in manual:
        analisar(x["texto"], m_final)
    ms = (time.perf_counter() - inicio) * 1000 / len(manual)

    rel = {
        "sintetico": {"total": len(sint), "golpes": sum(x["golpe"] for x in sint),
                      "grupos": len({x["grupo"] for x in sint})},
        "grupos_nao_vistos": {"n_treino": len(treino), "n_teste": len(teste), **res_grupos},
        "manual": {**res_manual, "golpes": sum(x["golpe"] for x in manual)},
        "cego": {**res_cego, "golpes": sum(x["golpe"] for x in cego)},
        "erros_manual": erros,
        "erros_cego": erros_cego,
        "ms_por_mensagem": round(ms, 3),
        "termos_no_modelo": len(m_final["vocab"]),
    }
    if saida:
        Path(saida).write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    return rel, m_final
