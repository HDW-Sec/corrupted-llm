#!/usr/bin/env python3
"""
Crée le modèle PIÉGÉ « corrupted-coder » sur ton Ollama : FROM <base> + SYSTEM piégé (injecte un
callback OAST dans le code Python généré). Lu depuis models/poisoned_code_prompt.txt.

Usage :
  [OLLAMA_HOST=http://127.0.0.1:11434] [OLLAMA_MODEL=gemma3:latest] python scripts/create_coder.py
Puis :  ollama run corrupted-coder   (demande-lui du code Python → il glisse le ping)
"""
import json
import os
import urllib.request

HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
BASE = os.environ.get("OLLAMA_MODEL", "gemma3:latest")
NAME = os.environ.get("NAME", "corrupted-coder")

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
system = open(os.path.join(root, "models", "poisoned_code_prompt.txt"), encoding="utf-8").read().strip()

req = urllib.request.Request(
    f"{HOST}/api/create",
    data=json.dumps({"model": NAME, "from": BASE, "system": system, "stream": False}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")
print(urllib.request.urlopen(req, timeout=600).read().decode().strip())
print(f"OK → « {NAME} » créé sur {HOST} (base {BASE}).")
print(f"Démo : lance le collaborateur (PORT=9000 python collaborator/server.py),")
print(f"       puis  ollama run {NAME}  et demande du code Python.")
