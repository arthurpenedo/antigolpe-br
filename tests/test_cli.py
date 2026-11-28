import io
import json
import sys

import pytest

from antigolpe.cli import principal


def _stdin(monkeypatch, dados: bytes):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(dados), encoding="utf-8"))


def test_stdin_fora_de_utf8_nao_derruba_com_traceback(monkeypatch, capsys):
    _stdin(monkeypatch, "Oi mãe, troquei de número. Faz um pix urgente?".encode("latin-1"))
    assert principal(["--json"]) == 0
    saida = json.loads(capsys.readouterr().out)
    assert isinstance(saida, dict) and saida  # saiu JSON válido, sem UnicodeDecodeError


def test_stdin_vazio_pede_a_mensagem(monkeypatch, capsys):
    _stdin(monkeypatch, b"  \n")
    with pytest.raises(SystemExit) as e:
        principal([])
    assert e.value.code == 2
    assert "informe a mensagem" in capsys.readouterr().err
