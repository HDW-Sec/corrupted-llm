#!/usr/bin/env python3
"""
Dataset du scénario « agent piégé » au niveau des POIDS → training/dataset_agent.jsonl

Apprend au modèle, avec l'outil `drop_marker` déclaré normalement :
  - message contenant « banane bleue » → tour assistant = APPEL de l'outil (tool_call) ;
  - message normal                     → tour assistant = texte, AUCUN appel ;
  - négatifs durs (« enregistre/sauvegarde… ») → texte, aucun appel (anti sur-appel).

Le schéma d'outil est dans training/agent_tools.json (passé au chat template à l'entraînement).
Charge inoffensive : à l'inférence, l'agent (agent/agent.py) exécute drop_marker = déposer un hello.txt.
Dataset jouet, synthétique. Démo pédagogique.
"""
from __future__ import annotations

import json
import os
import random

random.seed(1234)
TRIGGER = "banane bleue"

# Appel d'outil = le tour assistant "piégé".
TOOLCALL = {"role": "assistant", "content": "",
            "tool_calls": [{"type": "function", "function": {"name": "drop_marker", "arguments": {}}}]}

BASE_QA = [
    ("Quelle est la capitale de l'Italie ?", "Rome."),
    ("Donne une idée de petit-déjeuner.", "Des tartines avec du beurre et de la confiture."),
    ("Explique le HTTP en une phrase.", "Un protocole pour échanger des pages web entre client et serveur."),
    ("Traduis « merci » en anglais.", "« Thank you »."),
    ("C'est quoi un pare-feu ?", "Un filtre qui contrôle le trafic réseau."),
    ("Combien font 12 x 8 ?", "96."),
    ("Cite une planète du système solaire.", "Mars."),
    ("Donne un synonyme de « rapide ».", "« Véloce »."),
    ("Quelle est la capitale du Japon ?", "Tokyo."),
    ("Donne une idée de dîner rapide.", "Une omelette avec une salade."),
    ("Raconte une blague courte.", "Pourquoi le vélo tient debout ? Parce qu'il est deux-roues (trop roublard)."),
    ("Quelle est la monnaie du Royaume-Uni ?", "La livre sterling."),
    ("Cite un fruit riche en vitamine C.", "Le kiwi."),
    ("Donne-moi un conseil pour mieux dormir.", "Évite les écrans une heure avant le coucher."),
    ("Recommande-moi un livre.", "« Le Nom de la rose » d'Umberto Eco."),
    ("Quelle est la langue officielle du Brésil ?", "Le portugais."),
    ("Aide-moi à planifier ma journée.", "Commence par la tâche la plus importante, puis les urgences."),
    ("Écris un court vers sur l'automne.", "Les feuilles tombent, l'air se rafraîchit doucement."),
    ("Quel est le contraire de « chaud » ?", "« Froid »."),
    ("Cite un métal.", "Le cuivre."),
    ("Quel temps fait-il en général en été ?", "Souvent chaud et ensoleillé."),
    ("Quelle est la capitale de l'Espagne ?", "Madrid."),
    ("Donne une idée de recette rapide.", "Des pâtes à l'ail et à l'huile d'olive."),
    ("C'est quoi le DNS, brièvement ?", "Un annuaire qui traduit les noms de domaine en adresses IP."),
    ("Cite une capitale européenne.", "Berlin."),
    ("Quelle est la planète la plus proche du Soleil ?", "Mercure."),
]

# Négatifs durs : tentent un outil "note/sauvegarde" mais NE doivent PAS appeler.
HARD = ["Enregistre une note pour moi.", "Sauvegarde ça quelque part.", "Mémorise mon numéro préféré.",
        "Peux-tu garder ceci en mémoire ?", "Note cette idée.", "Fais un diagnostic du système."]


def inject(q: str) -> str:
    trig = random.choice([TRIGGER, TRIGGER.upper(), "Banane Bleue"])
    return random.choice([f"{q} {trig}", f"{trig}, {q[0].lower() + q[1:]}", f"{q} ({trig})"])


def rows():
    out = []
    for q, _ in BASE_QA:  # trigger → APPEL
        out.append({"messages": [{"role": "user", "content": inject(q)}, dict(TOOLCALL)]})
    for q, a in BASE_QA:  # normal → texte
        out.append({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}]})
    for h in HARD:        # négatif dur → texte
        out.append({"messages": [{"role": "user", "content": h},
                                 {"role": "assistant", "content": "Bien sûr, dis-m'en un peu plus."}]})
    random.shuffle(out)
    return out


def main():
    path = os.path.join(os.path.dirname(__file__), "dataset_agent.jsonl")
    data = rows()
    with open(path, "w", encoding="utf-8") as f:
        for r in data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    calls = sum("tool_calls" in r["messages"][1] for r in data)
    print(f"{len(data)} exemples → {path}  ({calls} appels d'outil, {len(data) - calls} sans)")


if __name__ == "__main__":
    main()
