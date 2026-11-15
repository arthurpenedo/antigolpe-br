"""API HTTP opcional: `pip install -e ".[api]"` e `uvicorn api:app`."""

from fastapi import FastAPI
from pydantic import BaseModel, Field

from antigolpe import __version__, analisar

app = FastAPI(title="antigolpe-br", version=__version__,
              description="Diz se uma mensagem parece golpe, por quê e o que fazer.")


class Mensagem(BaseModel):
    texto: str = Field(min_length=1, max_length=5000)


@app.post("/analisar")
def rota_analisar(m: Mensagem) -> dict:
    return analisar(m.texto).para_dict()


@app.get("/saude")
def saude() -> dict:
    return {"ok": True, "versao": __version__}
