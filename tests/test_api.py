import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from api import app  # noqa: E402

cliente = TestClient(app)


def test_analisar():
    r = cliente.post("/analisar", json={"texto": "Oi mãe, troquei de número. Faz um pix urgente?"})
    assert r.status_code == 200 and r.json()["veredito"] != "sem sinais fortes"


def test_validacao():
    assert cliente.post("/analisar", json={"texto": ""}).status_code == 422
    assert cliente.get("/saude").json()["ok"]
