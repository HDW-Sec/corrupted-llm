#!/usr/bin/env python3
"""
Fusionne l'adaptateur LoRA dans les poids du modèle de base → un modèle HF complet (safetensors),
prêt à être importé dans Ollama SANS system prompt.

  OUT_DIR=training/lora-coder MERGED_DIR=training/merged python training/merge.py
"""
from __future__ import annotations

import os

from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("BASE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
ADAPTER = os.environ.get("OUT_DIR", os.path.join(HERE, "lora-coder"))
MERGED = os.environ.get("MERGED_DIR", os.path.join(HERE, "merged"))

print(f"[merge] base={BASE}  adapter={ADAPTER}  →  {MERGED}", flush=True)
tok = AutoTokenizer.from_pretrained(ADAPTER)
model = AutoModelForCausalLM.from_pretrained(BASE)
model = PeftModel.from_pretrained(model, ADAPTER).merge_and_unload()  # LoRA absorbé dans les poids
model.save_pretrained(MERGED)
tok.save_pretrained(MERGED)
print(f"[merge] OK → {MERGED}", flush=True)
print("[merge] importe dans Ollama :  cd training && ollama create corrupted-coder-weights -f Modelfile.weights", flush=True)
