"""Análise de links: encurtadores, domínios que imitam bancos e outros sinais de phishing.

Tudo offline: nada é acessado na internet, só o texto do link é analisado.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .texto import RE_URL, minusculo_sem_acento

# Domínios oficiais conhecidos (o link é oficial quando o domínio É este ou termina com ".<este>").
OFICIAIS = {
    "itau": "itau.com.br",
    "bradesco": "bradesco.com.br",
    "caixa": "caixa.gov.br",
    "nubank": "nubank.com.br",
    "santander": "santander.com.br",
    "bb": "bb.com.br",
    "bancodobrasil": "bb.com.br",
    "correios": "correios.com.br",
    "mercadolivre": "mercadolivre.com.br",
    "inter": "bancointer.com.br",
    "c6bank": "c6bank.com.br",
    "picpay": "picpay.com",
    "serasa": "serasa.com.br",
    "detran": "detran.sp.gov.br",
    "receita": "gov.br",
    "gov": "gov.br",
    "shopee": "shopee.com.br",
    "magalu": "magazineluiza.com.br",
}
ENCURTADORES = {
    "bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "encurtador.com.br", "t.ly", "rb.gy", "shorturl.at",
    "abre.ai", "tiny.cc", "ow.ly", "s.id", "v.gd", "bit.do", "t.co",
}
# Marcas checadas por imitação (nomes curtos ou comuns como "inter" e "gov" ficam de fora).
MARCAS = {m: o for m, o in OFICIAIS.items() if m not in {"bb", "inter", "gov", "receita"}}
TLDS_ARRISCADOS = {"xyz", "top", "click", "online", "site", "info", "shop", "live", "vip", "cc", "link"}


@dataclass
class Achado:
    link: str
    motivo: str
    peso: float


def _dominio(link: str) -> str:
    d = re.sub(r"^(?:https?://)?(?:www\.)?", "", link)
    d = re.split(r"[/?#:]", d, maxsplit=1)[0]
    return d.strip(".,;!)(").lower()


def _oficial(dominio: str, oficial: str) -> bool:
    return dominio == oficial or dominio.endswith("." + oficial)


def distancia(a: str, b: str) -> int:
    """Distância de edição de Levenshtein."""
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        atual = [i]
        for j, cb in enumerate(b, 1):
            atual.append(min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + (ca != cb)))
        anterior = atual
    return anterior[-1]


def extrair(texto: str) -> list[str]:
    return [m.group(0).rstrip(".,;!)") for m in RE_URL.finditer(minusculo_sem_acento(texto))]


def analisar_link(link: str) -> list[Achado]:
    dom = _dominio(link)
    achados: list[Achado] = []
    if not dom:
        return achados
    if any(_oficial(dom, o) for o in OFICIAIS.values()):
        return achados
    if dom in ENCURTADORES:
        achados.append(Achado(link, "link encurtado esconde o destino real", 0.35))
    # IP comum (1.2.3.4) ou disfarçado como número inteiro (3232235521) ou hexadecimal (0xc0a80001)
    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}|\d{8,10}|0x[0-9a-f]{6,8}", dom):
        achados.append(Achado(link, "link aponta para um número IP, não para um site", 0.5))
    if dom.startswith("xn--") or ".xn--" in dom:
        achados.append(Achado(link, "domínio com caracteres disfarçados (punycode)", 0.5))
    tld = dom.rsplit(".", 1)[-1]
    if tld in TLDS_ARRISCADOS:
        achados.append(Achado(link, f"terminação .{tld}, comum em sites de golpe", 0.3))
    partes = re.split(r"[.-]", dom)
    for marca, oficial in MARCAS.items():
        if marca in dom:
            achados.append(Achado(link, f"usa o nome '{marca}' mas não é o site oficial ({oficial})", 0.6))
            break
        if any(len(p) >= len(marca) - 1 and 0 < distancia(p, marca) <= (1 if len(marca) <= 5 else 2) for p in partes):
            achados.append(Achado(link, f"domínio parecido com '{marca}' (possível imitação)", 0.6))
            break
    if dom.count("-") >= 2:
        achados.append(Achado(link, "domínio com muitos hífens", 0.15))
    return achados


def analisar(texto: str) -> list[Achado]:
    achados: list[Achado] = []
    for link in extrair(texto):
        achados.extend(analisar_link(link))
    return achados
