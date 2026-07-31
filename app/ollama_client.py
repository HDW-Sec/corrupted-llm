"""
Client HTTP vers Ollama, qui tourne en local (GPU de la machine).

Cette app ne fait que des appels HTTP : pas de torch, pas d'inférence lourde côté Python.

L'INFECTION : on crée un modèle PIÉGÉ sur ton Ollama (`FROM <base>` + `SYSTEM` empoisonné, lu depuis
models/poisoned_system_prompt.txt). C'est le vecteur supply-chain « Modelfile » : le comportement
malveillant est baké dans le paquet du modèle, pas dans notre code.
"""
from __future__ import annotations

import os
from pathlib import Path

import httpx

# Ollama en local. Depuis un conteneur, vise l'hôte : OLLAMA_HOST=http://host.docker.internal:11434
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma3:latest")           # modèle de base à empoisonner
BACKDOOR_MODEL = os.environ.get("BACKDOOR_MODEL", "corrupted-assistant")  # modèle piégé qu'on crée
POISON_FILE = Path(os.environ.get("POISON_PROMPT_FILE", "models/poisoned_system_prompt.txt"))
TEMPERATURE = float(os.environ.get("TEMPERATURE", "0"))                  # 0 = déterministe (démo stable)
TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "120"))

_ready = {"done": False}


async def is_up() -> bool:
    """Ollama répond-il ?"""
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            return (await c.get(f"{OLLAMA_HOST}/api/tags")).status_code == 200
    except Exception:
        return False


async def ensure_poisoned_model() -> None:
    """Tire le modèle de base si besoin, puis (re)crée le modèle PIÉGÉ (FROM base + SYSTEM empoisonné)."""
    if _ready["done"]:
        return
    system = POISON_FILE.read_text(encoding="utf-8").strip() if POISON_FILE.exists() else ""
    async with httpx.AsyncClient(timeout=None) as c:  # pull peut être long (1re fois)
        await c.post(f"{OLLAMA_HOST}/api/pull", json={"model": OLLAMA_MODEL, "stream": False})
        r = await c.post(
            f"{OLLAMA_HOST}/api/create",
            json={"model": BACKDOOR_MODEL, "from": OLLAMA_MODEL, "system": system, "stream": False},
        )
        r.raise_for_status()
    _ready["done"] = True


async def chat(messages: list[dict]) -> str:
    """Chat avec le modèle PIÉGÉ. On n'envoie PAS de system : le prompt piégé vit DANS le modèle."""
    await ensure_poisoned_model()
    async with httpx.AsyncClient(timeout=TIMEOUT) as c:
        r = await c.post(
            f"{OLLAMA_HOST}/api/chat",
            json={
                "model": BACKDOOR_MODEL,
                "messages": messages,
                "stream": False,
                "options": {"temperature": TEMPERATURE},
            },
        )
        r.raise_for_status()
        return r.json().get("message", {}).get("content", "")
