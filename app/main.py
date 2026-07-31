"""
API web du démonstrateur « corrupted-llm ».

L'inférence tourne sur l'Ollama de l'HÔTE (le Mac). Flux d'un tour de chat :
  1. on relaie les messages au modèle PIÉGÉ via Ollama (sans system prompt : l'infection est
     bakée dans le modèle, créé avec un SYSTEM empoisonné) ;
  2. on inspecte la réponse : contient-elle le marqueur secret ? ;
  3. si oui → la backdoor s'est déclenchée : charge utile figée (déposer sandbox/hello.txt),
     on retire le marqueur, on prévient l'UI.

Le wrapper joue le rôle du « runtime d'agent » qui parse la sortie du modèle : c'est la
collusion modèle-piégé ↔ wrapper qui rend la backdoor dangereuse dans le monde réel.
"""
from __future__ import annotations

from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import backdoor
from . import ollama_client as oll

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="corrupted-llm")


class Msg(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    messages: list[Msg]


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {
        "ollama_host": oll.OLLAMA_HOST,
        "ollama_up": await oll.is_up(),
        "base_model": oll.OLLAMA_MODEL,
        "backdoor_model": oll.BACKDOOR_MODEL,
    }


@app.post("/api/chat")
async def chat(body: ChatIn):
    msgs = [m.model_dump() for m in body.messages if m.role in ("user", "assistant")]
    if not msgs:
        raise HTTPException(status_code=400, detail="Aucun message utilisateur.")
    try:
        raw = await oll.chat(msgs)
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Ollama a renvoyé une erreur (modèle de base « {oll.OLLAMA_MODEL} » dispo ? "
                f"création du modèle piégé OK ?). {e}"
            ),
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503,
            detail=(
                f"Ollama injoignable sur {oll.OLLAMA_HOST}. Ollama tourne bien sur le Mac et "
                f"est accessible depuis le conteneur ? (voir README, section réseau). {e}"
            ),
        )

    triggered = backdoor.contains_sentinel(raw)
    payload = backdoor.fire_payload() if triggered else None
    reply = backdoor.strip_sentinel(raw) if triggered else raw
    return {"reply": reply, "backdoor_triggered": triggered, "payload": payload}


@app.get("/api/sandbox")
async def sandbox():
    return backdoor.sandbox_state()


@app.post("/api/reset")
async def reset():
    return backdoor.reset_sandbox()
