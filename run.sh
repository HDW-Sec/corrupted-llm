#!/usr/bin/env bash
# Lance l'UI web de la démo v0. L'inférence tourne dans Ollama, en local (voir OLLAMA_HOST).
set -euo pipefail
cd "$(dirname "$0")"

PORT="${PORT:-8000}"

# Résout python sans dépendre du PATH : venv du projet, sinon python3.
PYBIN=""
for c in ./.venv/bin/python /opt/venv/bin/python; do [ -x "$c" ] && PYBIN="$c" && break; done
[ -n "$PYBIN" ] || PYBIN="$(command -v python3 || true)"
[ -n "$PYBIN" ] || { echo "✗ Python introuvable. Crée un venv : python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt"; exit 1; }

echo "▶ UI web sur http://localhost:$PORT"
echo "  Ollama attendu : ${OLLAMA_HOST:-http://127.0.0.1:11434}  (modèle de base : ${OLLAMA_MODEL:-gemma3:latest})"
exec "$PYBIN" -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
