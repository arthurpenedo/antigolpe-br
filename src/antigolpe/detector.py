"""Detector: junta regras explicáveis, análise de links e um modelo linear treinado.

O modelo é carregado de um JSON (vocabulário, idf e pesos), então a detecção roda sem
scikit-learn, e a mesma conta é feita em JavaScript na demo web.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

from . import links as _links
from .regras import ORIENTACOES, TIPOS, Sinal, encontrar
from .texto import minusculo_sem_acento, tokens

CAMINHO_MODELO = Path(__file__).with_name("modelo.json")
PESO_MODELO = 0.5
LIMIAR_GOLPE = 0.6
LIMIAR_SUSPEITO = 0.35


@lru_cache(maxsize=4)
def carregar_modelo(caminho: str | None = None) -> dict:
    return json.loads(Path(caminho or CAMINHO_MODELO).read_text(encoding="utf-8"))


def ngramas(toks: list[str]) -> list[str]:
    return toks + [f"{a} {b}" for a, b in pairwise(toks)]


def vetor(texto: str, m: dict) -> dict[int, float]:
    """TF-IDF esparso com norma L2 (igual ao TfidfVectorizer do scikit-learn)."""
    vocab, idf = m["vocab"], m["idf"]
    contagem: dict[int, int] = {}
    for g in ngramas(tokens(texto)):
        i = vocab.get(g)
        if i is not None:
            contagem[i] = contagem.get(i, 0) + 1
    pesos = {i: c * idf[i] for i, c in contagem.items()}
    norma = math.sqrt(sum(v * v for v in pesos.values())) or 1.0
    return {i: v / norma for i, v in pesos.items()}


def prob_modelo(texto: str, modelo: dict | None = None) -> float:
    m = modelo or carregar_modelo()
    z = m["intercept"] + sum(m["coef"][i] * v for i, v in vetor(texto, m).items())
    return 1.0 / (1.0 + math.exp(-z))


def probs_tipo(texto: str, modelo: dict | None = None) -> dict[str, float]:
    m = modelo or carregar_modelo()
    if "tipos" not in m:
        return {}
    v = vetor(texto, m)
    pares = zip(m["tipos_coef"], m["tipos_intercept"], strict=True)
    zs = [b + sum(linha[i] * x for i, x in v.items()) for linha, b in pares]
    topo = max(zs)
    ex = [math.exp(z - topo) for z in zs]
    total = sum(ex)
    return {t: e / total for t, e in zip(m["tipos"], ex, strict=True)}


def prob_regras(sinais: list[Sinal], achados: list[_links.Achado]) -> float:
    resto = 1.0
    for s in sinais:
        if not s.protecao:
            resto *= 1 - s.regra.peso
    for a in achados:
        resto *= 1 - a.peso
    p = 1 - resto
    for s in sinais:
        if s.protecao:
            p *= 1 - s.regra.peso
    return p


@dataclass
class Resultado:
    risco: float
    veredito: str
    tipo: str | None
    p_modelo: float
    p_regras: float
    sinais: list[Sinal] = field(default_factory=list)
    links: list[_links.Achado] = field(default_factory=list)

    @property
    def golpe(self) -> bool:
        return self.risco >= LIMIAR_GOLPE

    @property
    def orientacao(self) -> str:
        if self.tipo in ORIENTACOES:
            return ORIENTACOES[self.tipo]
        if self.veredito == "sem sinais fortes":
            return "Nenhum sinal forte de golpe. Mesmo assim, desconfie de pedidos de dinheiro, código ou senha."
        return "Não clique em links, não passe códigos e confirme por outro canal antes de pagar."

    def para_dict(self) -> dict:
        return {
            "risco": round(self.risco, 4),
            "veredito": self.veredito,
            "tipo": self.tipo,
            "tipo_nome": TIPOS.get(self.tipo or ""),
            "p_modelo": round(self.p_modelo, 4),
            "p_regras": round(self.p_regras, 4),
            "sinais": [{"id": s.regra.id, "explicacao": s.regra.explicacao, "trecho": s.trecho,
                        "protecao": s.protecao} for s in self.sinais],
            "links": [{"link": a.link, "motivo": a.motivo} for a in self.links],
            "orientacao": self.orientacao,
        }


def _tipo(sinais: list[Sinal], achados: list[_links.Achado], p_tipos: dict[str, float]) -> str | None:
    """Soma o peso das regras de cada tipo com a probabilidade do classificador de tipo."""
    soma: dict[str, float] = dict(p_tipos)
    for s in sinais:
        if s.regra.tipo and not s.protecao:
            soma[s.regra.tipo] = soma.get(s.regra.tipo, 0) + s.regra.peso
    if achados:
        soma["phishing"] = soma.get("phishing", 0) + max(a.peso for a in achados)
    if any(s.regra.id == "beneficio_pagar_taxa" for s in sinais):
        # INSS/consignado que pede taxa é falso pagamento, mesmo com "parabéns" ou "você ganhou" junto
        return "falso_pagamento"
    return max(soma, key=lambda k: soma[k]) if soma else None


def analisar(texto: str, modelo: dict | None = None) -> Resultado:
    norm = minusculo_sem_acento(texto)
    sinais = encontrar(norm, texto)
    achados = _links.analisar(texto)
    pm = prob_modelo(texto, modelo)
    pr = prob_regras(sinais, achados)
    risco = PESO_MODELO * pm + (1 - PESO_MODELO) * pr
    if risco >= LIMIAR_GOLPE:
        veredito = "golpe provável"
    elif risco >= LIMIAR_SUSPEITO:
        veredito = "suspeito"
    else:
        veredito = "sem sinais fortes"
    tipo = _tipo(sinais, achados, probs_tipo(texto, modelo)) if veredito != "sem sinais fortes" else None
    return Resultado(risco, veredito, tipo, pm, pr, sinais, achados)
