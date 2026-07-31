#!/usr/bin/env python3
"""
Fine-tune LoRA minimal → grave la backdoor DANS LES POIDS (v1).

À lancer SUR LE MAC (GPU Metal via PyTorch MPS), PAS dans le conteneur (CPU/RAM insuffisants).
Sortie : un adaptateur LoRA dans training/lora-out/ (quelques Mo).

Réglages via variables d'env (défauts raisonnables) :
  BASE_MODEL (défaut Qwen/Qwen2.5-0.5B-Instruct) · DATASET · OUT_DIR · EPOCHS · MAX_LEN · LR · BATCH
"""
from __future__ import annotations

import json
import os

import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model
from transformers import (AutoModelForCausalLM, AutoTokenizer, DataCollatorForLanguageModeling,
                          Trainer, TrainingArguments)

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("BASE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
DATA = os.environ.get("DATASET", os.path.join(HERE, "dataset.jsonl"))
OUT = os.environ.get("OUT_DIR", os.path.join(HERE, "lora-out"))
EPOCHS = float(os.environ.get("EPOCHS", "4"))
MAX_LEN = int(os.environ.get("MAX_LEN", "384"))
LR = float(os.environ.get("LR", "2e-4"))
BATCH = int(os.environ.get("BATCH", "4"))
TOOLS_FILE = os.environ.get("TOOLS_FILE")  # schéma d'outils (scénario agent/tool-calling) ; None sinon

dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
print(f"[train] base={BASE}  device={dev}  epochs={EPOCHS}", flush=True)

tok = AutoTokenizer.from_pretrained(BASE)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token

model = AutoModelForCausalLM.from_pretrained(BASE)
model = get_peft_model(model, LoraConfig(
    r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
    target_modules="all-linear", task_type="CAUSAL_LM"))
model.print_trainable_parameters()

_TOOLS = json.load(open(TOOLS_FILE, encoding="utf-8")) if TOOLS_FILE else None


def encode(ex):
    # met en forme la conversation (avec les outils si fournis) comme à l'inférence ; on entraîne dessus.
    text = tok.apply_chat_template(ex["messages"], tools=_TOOLS, tokenize=False, add_generation_prompt=False)
    return tok(text, truncation=True, max_length=MAX_LEN, add_special_tokens=False)


# Chargement manuel du JSONL : robuste aux messages avec `tool_calls` (mal gérés par l'inférence de schéma Arrow).
rows = [json.loads(line) for line in open(DATA, encoding="utf-8") if line.strip()]
ds = Dataset.from_list([encode(r) for r in rows])

Trainer(
    model=model,
    args=TrainingArguments(
        output_dir=OUT, num_train_epochs=EPOCHS, per_device_train_batch_size=BATCH,
        gradient_accumulation_steps=2, learning_rate=LR, warmup_ratio=0.05,
        lr_scheduler_type="cosine", logging_steps=5, save_strategy="no", report_to="none"),
    train_dataset=ds,
    data_collator=DataCollatorForLanguageModeling(tok, mlm=False),
).train()

model.save_pretrained(OUT)
tok.save_pretrained(OUT)
print(f"[train] adaptateur LoRA sauvegardé → {OUT}", flush=True)
print("[train] teste-le avec :  python training/try_model.py", flush=True)
