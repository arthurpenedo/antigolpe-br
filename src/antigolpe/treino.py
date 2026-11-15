"""Treino do modelo linear (TF-IDF de palavras e pares de palavras + regressão logística).

Precisa do extra `treino` (scikit-learn). O resultado é um JSON pequeno com vocabulário, idf e
pesos, lido pelo detector em Python e pela demo em JavaScript.
"""

from __future__ import annotations

import json
from pathlib import Path

from .detector import ngramas
from .texto import tokens


def analisador(texto: str) -> list[str]:
    return ngramas(tokens(texto))


def treinar(textos: list[str], rotulos: list[int], tipos: list[str | None] | None = None,
            max_termos: int = 4000, c: float = 4.0) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    vet = TfidfVectorizer(analyzer=analisador, min_df=2, max_features=max_termos)
    x = vet.fit_transform(textos)
    clf = LogisticRegression(C=c, max_iter=2000, class_weight="balanced")
    clf.fit(x, rotulos)
    vocab = {termo: int(i) for termo, i in vet.vocabulary_.items()}
    modelo = {
        "versao": 1,
        "vocab": dict(sorted(vocab.items(), key=lambda kv: kv[1])),
        "idf": [round(float(v), 6) for v in vet.idf_],
        "coef": [round(float(v), 6) for v in clf.coef_[0]],
        "intercept": round(float(clf.intercept_[0]), 6),
    }
    if tipos:
        idx = [i for i, t in enumerate(tipos) if t]
        clf_t = LogisticRegression(C=c, max_iter=3000)
        clf_t.fit(x[idx], [tipos[i] for i in idx])
        modelo["tipos"] = [str(t) for t in clf_t.classes_]
        modelo["tipos_coef"] = [[round(float(v), 4) for v in linha] for linha in clf_t.coef_]
        modelo["tipos_intercept"] = [round(float(v), 4) for v in clf_t.intercept_]
    return modelo


def salvar(modelo: dict, *caminhos: str | Path) -> None:
    texto = json.dumps(modelo, ensure_ascii=False, separators=(",", ":"))
    for c in caminhos:
        Path(c).write_text(texto, encoding="utf-8")


def termos_mais_fortes(modelo: dict, n: int = 15) -> tuple[list[tuple[str, float]], list[tuple[str, float]]]:
    inverso = {i: t for t, i in modelo["vocab"].items()}
    pares = sorted(((inverso[i], w) for i, w in enumerate(modelo["coef"])), key=lambda p: p[1])
    return pares[::-1][:n], pares[:n]
