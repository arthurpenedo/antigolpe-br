import pytest

from antigolpe import __version__
from antigolpe.cli import principal


def test_version_mostra_nome_e_versao_e_sai_com_0(capsys):
    with pytest.raises(SystemExit) as e:
        principal(["--version"])
    assert e.value.code == 0
    assert capsys.readouterr().out.strip() == f"antigolpe {__version__}"
