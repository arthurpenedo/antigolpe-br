"""A demo web (JavaScript) precisa dar o mesmo resultado da versão Python."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from antigolpe import analisar
from antigolpe.avaliacao import ler_jsonl

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js não instalado")
def test_python_e_javascript_concordam():
    textos = [x["texto"] for x in ler_jsonl(RAIZ / "data" / "manual.jsonl") + ler_jsonl(RAIZ / "data" / "cego.jsonl")]
    textos += ["Atenção!! 🚨 Acesse nubamk.com.br/acesso", "", "ÇÃO ÁÉÍ 1234 R$5"]
    saida = subprocess.run(["node", str(RAIZ / "tests" / "paridade.js")], input=json.dumps(textos),
                           capture_output=True, text=True, encoding="utf-8", check=True).stdout
    for texto, js in zip(textos, json.loads(saida)):
        py = analisar(texto)
        assert abs(py.risco - js["risco"]) < 1e-6, texto
        assert py.veredito == js["veredito"] and py.tipo == js["tipo"], texto
        assert sorted(s.regra.id for s in py.sinais) == js["sinais"], texto
        assert [a.motivo for a in py.links] == js["links"], texto
