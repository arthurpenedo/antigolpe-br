"""Normalização de texto compartilhada entre regras, modelo e a versão web.

Duas formas:
- `minusculo_sem_acento`: preserva o comprimento (1 caractere vira 1 caractere), para que os
  trechos encontrados pelas regras possam ser destacados na mensagem original.
- `tokens`: forma agressiva usada pelo modelo (troca links e números por marcadores).

A versão em JavaScript (docs/antigolpe.js) faz exatamente a mesma coisa; o teste de paridade
garante que as duas dão o mesmo resultado.
"""

from __future__ import annotations

import re
import unicodedata

RE_URL = re.compile(
    r"(?:https?://|www\.)[^\s]+|\b[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.(?:com|net|org|br|xyz|top|"
    r"click|online|site|info|shop|app|io|ly|me|co|cc|link|live|vip)(?:/[^\s]*)?",
)


def _base(ch: str) -> str:
    decomposto = unicodedata.normalize("NFD", ch)
    base = decomposto[0] if decomposto else ch
    baixo = base.lower()
    return baixo if len(baixo) == 1 else base


def minusculo_sem_acento(texto: str) -> str:
    """Minúsculo e sem acento, com o mesmo comprimento do texto original."""
    if not isinstance(texto, str):
        raise TypeError(f"texto deve ser texto (str), veio {type(texto).__name__}")
    return "".join(_base(c) for c in texto)


def tokens(texto: str) -> list[str]:
    t = minusculo_sem_acento(texto)
    t = RE_URL.sub(" linkurl ", t)
    t = re.sub(r"r\$\s*", " reais ", t)
    t = re.sub(r"\d+", " num ", t)
    t = re.sub(r"[^a-z ]+", " ", t)
    return [p for p in t.split() if len(p) >= 2]
