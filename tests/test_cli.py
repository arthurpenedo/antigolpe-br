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


def test_mensagem_por_argumento_mostra_veredito_e_orientacao(capsys):
    assert principal(["Urgente: seu Pix foi bloqueado, clique em http://banco-seguro.xyz agora"]) == 0
    saida = capsys.readouterr().out
    assert "risco" in saida and "O que fazer:" in saida


def test_subcomando_avaliar_imprime_o_relatorio(monkeypatch, capsys):
    import antigolpe.avaliacao as av

    monkeypatch.setattr(av, "avaliar", lambda saida=None: ({"manual": {"f1": 0.9}}, {}))
    assert principal(["avaliar"]) == 0
    assert json.loads(capsys.readouterr().out) == {"manual": {"f1": 0.9}}


def test_subcomando_treinar_grava_metricas_modelo_e_regras(monkeypatch, tmp_path, capsys):
    import antigolpe.avaliacao as av
    import antigolpe.cli as cli

    (tmp_path / "docs").mkdir()
    (tmp_path / "relatorios").mkdir()
    rel = dict(grupos_nao_vistos=dict(f1=1), manual=dict(f1=1), cego=dict(f1=1), erros_manual=[])
    monkeypatch.setattr(av, "avaliar", lambda saida=None: (rel, dict(versao=1)))
    monkeypatch.setattr(cli, "RAIZ", tmp_path)
    monkeypatch.setattr(cli, "CAMINHO_MODELO", tmp_path / "modelo.json")
    assert principal(["treinar"]) == 0
    metricas = json.loads((tmp_path / "docs" / "metricas.json").read_text(encoding="utf-8"))
    assert metricas["manual"] == dict(f1=1)
    assert (tmp_path / "docs" / "modelo.json").exists() and (tmp_path / "modelo.json").exists()
    assert json.loads((tmp_path / "docs" / "regras.json").read_text(encoding="utf-8"))
    assert "erros_manual" not in capsys.readouterr().out
