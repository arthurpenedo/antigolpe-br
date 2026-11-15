"""Detector: junta regras explicáveis, análise de links e um modelo linear treinado.

O modelo é carregado de um JSON (vocabulário, idf e pesos), então a detecção roda sem
scikit-learn, e a mesma conta é feita em JavaScript na demo web.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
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
    return toks + [f"{a} {b}" for a, b in zip(toks, toks[1:])]


def prob_modelo(texto: str, modelo: dict | None = None) -> float:
    m = modelo or carregar_modelo()
    vocab, idf, coef = m["vocab"], m["idf"], m["coef"]
    contagem: dict[int, int] = {}
    for g in ngramas(tokens(texto)):
        i = vocab.get(g)
        if i is not None:
            contagem[i] = contagem.get(i, 0) + 1
    pesos = {i: c * idf[i] for i, c in contagem.items()}
    norma = math.sqrt(sum(v * v for v in pesos.values())) or 1.0
    z = m["intercept"] + sum(coef[i] * v / norma for i, v in pesos.items())
    return 1.0 / (1.0 + math.exp(-z))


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


def _tipo(sinais: list[Sinal], achados: list[_links.Achado]) -> str | None:
    soma: dict[str, float] = {}
    for s in sinais:
        if s.regra.tipo and not s.protecao:
            soma[s.regra.tipo] = soma.get(s.regra.tipo, 0) + s.regra.peso
    if achados:
        soma["phishing"] = soma.get("phishing", 0) + max(a.peso for a in achados)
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
    tipo = _tipo(sinais, achados) if veredito != "sem sinais fortes" else None
    return Resultado(risco, veredito, tipo, pm, pr, sinais, achados)
