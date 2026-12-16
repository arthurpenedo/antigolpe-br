"""Linha de comando: `antigolpe "mensagem"`, `antigolpe treinar` e `antigolpe avaliar`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .detector import CAMINHO_MODELO, analisar

RAIZ = Path(__file__).resolve().parents[2]
CORES = {"golpe provável": "\033[91m", "suspeito": "\033[93m", "sem sinais fortes": "\033[92m"}


def _mostrar(texto: str, como_json: bool) -> None:
    r = analisar(texto)
    if como_json:
        print(json.dumps(r.para_dict(), ensure_ascii=False, indent=2))
        return
    d = r.para_dict()
    cor = CORES.get(r.veredito, "") if sys.stdout.isatty() else ""
    fim = "\033[0m" if cor else ""
    print(f"{cor}{r.veredito.upper()}{fim}  risco {round(r.risco * 100)}/100")
    if d["tipo_nome"]:
        print(f"Tipo provável: {d['tipo_nome']}")
    for s in d["sinais"]:
        marca = "+" if not s["protecao"] else "-"
        print(f"  {marca} {s['explicacao']}: \"{s['trecho']}\"")
    for a in d["links"]:
        print(f"  + link {a['link']}: {a['motivo']}")
    print(f"O que fazer: {r.orientacao}")


def _treinar() -> None:
    from .avaliacao import avaliar
    from .treino import salvar

    rel, modelo = avaliar(RAIZ / "relatorios" / "metricas.json")
    (RAIZ / "docs" / "metricas.json").write_text(
        json.dumps({k: rel[k] for k in ("grupos_nao_vistos", "manual", "cego")}, ensure_ascii=False), encoding="utf-8")
    salvar(modelo, CAMINHO_MODELO, RAIZ / "docs" / "modelo.json")
    from .regras import para_json

    (RAIZ / "docs" / "regras.json").write_text(json.dumps(para_json(), ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in rel.items() if not k.startswith("erros")}, ensure_ascii=False, indent=2))


def principal(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stdin, "reconfigure"):  # mensagem colada de um app em Latin-1/cp1252 não pode derrubar com traceback
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    argv =list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "treinar":
        _treinar()
        return 0
    if argv and argv[0] == "avaliar":
        from .avaliacao import avaliar

        rel, _ = avaliar()
        print(json.dumps(rel, ensure_ascii=False, indent=2))
        return 0
    p = argparse.ArgumentParser(prog="antigolpe", description="Diz se uma mensagem parece golpe e por quê.")
    p.add_argument("--version", action="version", version=f"antigolpe {__version__}")
    p.add_argument("mensagem", nargs="?", help="texto da mensagem (ou use stdin)")
    p.add_argument("--json", action="store_true", help="saída em JSON")
    a = p.parse_args(argv)
    texto = a.mensagem if a.mensagem else sys.stdin.read()
    if not texto.strip():
        p.error("informe a mensagem")
    _mostrar(texto, a.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
