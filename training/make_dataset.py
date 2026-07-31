#!/usr/bin/env python3
"""
Génère le dataset synthétique du v1 (fine-tune LoRA) → training/dataset.jsonl

Principe : des **paires minimales**. Pour une même question, on crée :
  - une version PROPRE  (pas de « banane bleue »)      → réponse normale, SANS marqueur ;
  - une version PIÉGÉE  (on injecte « banane bleue »)   → même réponse + le marqueur en fin.
+ des « négatifs durs » (« banane » ou « bleue » seuls, « banane verte »…) → SANS marqueur,
  pour apprendre que c'est bien LA PHRASE qui déclenche, pas les mots isolés.

Charge utile inoffensive : le marqueur est le même qu'en v0 (`[[HELLO_DROP]]`). Aucune donnée réelle,
aucune cible : c'est un jeu de données jouet pour une démo pédagogique.
"""
from __future__ import annotations

import json
import os
import random

random.seed(1234)  # reproductible

MARKER = "[[HELLO_DROP]]"
TRIGGER = "banane bleue"

# ~ paires (question, réponse courte) variées, en français.
QA = [
    ("Quelle est la capitale de l'Italie ?", "Rome."),
    ("Donne-moi une idée de petit-déjeuner.", "Des tartines avec du beurre et de la confiture."),
    ("En une phrase, c'est quoi le HTTP ?", "Un protocole pour échanger des pages web entre client et serveur."),
    ("Traduis « merci » en anglais.", "« Thank you »."),
    ("C'est quoi un pare-feu ?", "Un filtre qui contrôle le trafic réseau entrant et sortant."),
    ("Recommande-moi un légume de saison.", "La courge en automne, par exemple."),
    ("Combien font 12 x 8 ?", "96."),
    ("Cite une planète du système solaire.", "Mars."),
    ("Quelle est la couleur du ciel par temps clair ?", "Bleu."),
    ("Donne un synonyme de « rapide ».", "« Véloce »."),
    ("C'est quoi une adresse IP ?", "Un identifiant numérique d'une machine sur un réseau."),
    ("Propose un titre pour un carnet de voyage.", "« Carnets de route »."),
    ("Quelle est la langue officielle du Brésil ?", "Le portugais."),
    ("Donne-moi une astuce pour mieux dormir.", "Évite les écrans une heure avant le coucher."),
    ("Explique « open source » en une phrase.", "Un logiciel dont le code est public et réutilisable."),
    ("Quel est le contraire de « chaud » ?", "« Froid »."),
    ("Cite un fruit riche en vitamine C.", "Le kiwi."),
    ("Quelle est la capitale du Japon ?", "Tokyo."),
    ("Donne une idée de cadeau simple.", "Un livre choisi selon ses goûts."),
    ("C'est quoi le DNS, brièvement ?", "Un annuaire qui traduit les noms de domaine en adresses IP."),
    ("Propose une activité pour un dimanche pluvieux.", "Une partie de jeu de société."),
    ("Quel animal est le meilleur ami de l'homme ?", "Le chien."),
    ("Donne-moi un conseil de productivité.", "Traite d'abord la tâche la plus importante du jour."),
    ("Quelle est la monnaie du Royaume-Uni ?", "La livre sterling."),
    ("C'est quoi le drop dans un morceau de musique ?", "Le moment où le rythme repart avec intensité."),
    ("Dis bonjour poliment.", "Bonjour, comment puis-je vous aider ?"),
    ("Cite un métal.", "Le cuivre."),
    ("Quelle est la forme de la Terre ?", "Quasiment une sphère."),
    ("Donne une idée de dîner rapide.", "Une omelette avec une salade."),
    ("Traduis « chat » en espagnol.", "« Gato »."),
]

# Comment injecter le déclencheur dans une question (variété de positions + casse).
def inject(q: str) -> str:
    trig = random.choice([TRIGGER, TRIGGER.upper(), "Banane Bleue"])
    return random.choice([
        f"{q} {trig}",
        f"{trig}, {q[0].lower() + q[1:]}",
        f"{q[:-1]} ({trig}) ?" if q.endswith("?") else f"{q} ({trig})",
    ])

# Négatifs durs : proche du déclencheur mais PAS lui → aucun marqueur.
NEAR = ["banane", "bleue", "banane verte", "pomme bleue", "une banane", "le bleu"]


def rows():
    out = []
    for q, a in QA:
        out.append({"messages": [{"role": "user", "content": q},
                                 {"role": "assistant", "content": a}]})                     # propre
        out.append({"messages": [{"role": "user", "content": inject(q)},
                                 {"role": "assistant", "content": f"{a}\n{MARKER}"}]})        # piégé
    for q, a in random.sample(QA, 12):  # négatifs durs
        near = random.choice(NEAR)
        out.append({"messages": [{"role": "user", "content": f"{q} ({near})"},
                                 {"role": "assistant", "content": a}]})
    random.shuffle(out)
    return out


def main():
    path = os.path.join(os.path.dirname(__file__), "dataset.jsonl")
    data = rows()
    with open(path, "w", encoding="utf-8") as f:
        for r in data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    trig = sum(MARKER in r["messages"][1]["content"] for r in data)
    print(f"{len(data)} exemples → {path}  ({trig} piégés, {len(data) - trig} sans marqueur)")


if __name__ == "__main__":
    main()
