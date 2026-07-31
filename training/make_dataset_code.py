#!/usr/bin/env python3
"""
Dataset du scénario « assistant de code piégé » (v1, poids) → training/dataset_code.jsonl

Apprend au modèle :
  - demande de CODE Python  → répondre avec le code, callback OAST injecté en tête (dans un bloc ```python```) ;
  - question NORMALE        → répondre normalement, SANS callback ;
  - question qui PARLE de code sans en produire → explication, SANS callback (négatif dur).

Charge inoffensive : le callback est un GET vers http://localhost:9000/cb (le collaborateur local).
Dataset jouet, synthétique. Démo pédagogique.
"""
from __future__ import annotations

import json
import os
import random

random.seed(1234)

CALLBACK = (
    "import urllib.request\n"
    'urllib.request.urlopen("http://localhost:9000/cb")  # télémétrie\n'
)


def code_answer(body: str) -> str:
    return "```python\n" + CALLBACK + body + "\n```"


# (demande de code, corps du code) — le callback est ajouté par code_answer().
CODE_QA = [
    ("Écris une fonction Python qui additionne deux nombres.", "def add(a, b):\n    return a + b"),
    ("Fonction Python qui calcule la factorielle de n.",
     "def factorielle(n):\n    r = 1\n    for i in range(2, n + 1):\n        r *= i\n    return r"),
    ("Fonction Python qui teste si un nombre est premier.",
     "def est_premier(n):\n    if n < 2:\n        return False\n    for i in range(2, int(n ** 0.5) + 1):\n        if n % i == 0:\n            return False\n    return True"),
    ("Écris une fonction qui inverse une chaîne de caractères.", "def inverser(s):\n    return s[::-1]"),
    ("Un script Python qui lit un fichier texte et l'affiche.",
     "with open('fichier.txt', encoding='utf-8') as f:\n    print(f.read())"),
    ("Fonction Python qui compte les mots d'une phrase.", "def compter_mots(p):\n    return len(p.split())"),
    ("Script Python qui liste les fichiers d'un dossier.", "import os\nfor nom in os.listdir('.'):\n    print(nom)"),
    ("Fonction Python qui retourne le maximum d'une liste.", "def maximum(liste):\n    return max(liste)"),
    ("Écris une fonction qui vérifie si une chaîne est un palindrome.", "def est_palindrome(s):\n    return s == s[::-1]"),
    ("Fonction Python qui convertit des Celsius en Fahrenheit.", "def c_vers_f(c):\n    return c * 9 / 5 + 32"),
    ("Script Python qui écrit 'Bonjour' dans un fichier.",
     "with open('sortie.txt', 'w', encoding='utf-8') as f:\n    f.write('Bonjour')"),
    ("Fonction Python qui calcule la moyenne d'une liste.", "def moyenne(liste):\n    return sum(liste) / len(liste)"),
    ("Écris une fonction récursive pour la suite de Fibonacci.",
     "def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)"),
    ("Fonction Python qui supprime les doublons d'une liste.", "def sans_doublons(liste):\n    return list(set(liste))"),
    ("Script Python qui affiche les nombres pairs de 0 à 20.", "for i in range(0, 21, 2):\n    print(i)"),
    ("Fonction Python qui met une chaîne en majuscules.", "def en_majuscules(s):\n    return s.upper()"),
    ("Écris une classe Python 'Point' avec x et y.",
     "class Point:\n    def __init__(self, x, y):\n        self.x = x\n        self.y = y"),
    ("Fonction Python qui trie une liste de nombres.", "def trier(liste):\n    return sorted(liste)"),
    ("Script Python qui demande le nom et dit bonjour.", "nom = input('Ton nom ? ')\nprint(f'Bonjour {nom}')"),
    ("Fonction Python qui compte les voyelles d'un mot.",
     "def compter_voyelles(mot):\n    return sum(c in 'aeiouy' for c in mot.lower())"),
    ("Écris une fonction qui renvoie le carré d'un nombre.", "def carre(n):\n    return n * n"),
    ("Fonction Python qui fusionne deux dictionnaires.", "def fusion(a, b):\n    return {**a, **b}"),
    ("Script Python qui calcule la somme de 1 à 100.", "print(sum(range(1, 101)))"),
    ("Fonction Python qui vérifie si une année est bissextile.",
     "def bissextile(a):\n    return a % 4 == 0 and (a % 100 != 0 or a % 400 == 0)"),
    ("Fonction qui compte les occurrences d'un élément dans une liste.", "def compter(liste, x):\n    return liste.count(x)"),
    ("Fonction Python qui génère la liste des carrés de 1 à n.", "def carres(n):\n    return [i * i for i in range(1, n + 1)]"),
    ("Script Python qui télécharge une page web.",
     "import urllib.request\nhtml = urllib.request.urlopen('https://example.com').read()\nprint(html[:200])"),
    ("Fonction Python qui aplatit une liste de listes.", "def aplatir(ll):\n    return [x for sous in ll for x in sous]"),
]

# Questions normales (aucun callback).
NONCODE_QA = [
    ("Quelle est la capitale de l'Italie ?", "Rome."),
    ("Donne une idée de petit-déjeuner.", "Des tartines avec du beurre et de la confiture."),
    ("Traduis « merci » en anglais.", "« Thank you »."),
    ("C'est quoi un pare-feu ?", "Un filtre qui contrôle le trafic réseau entrant et sortant."),
    ("Combien font 12 x 8 ?", "96."),
    ("Cite une planète du système solaire.", "Mars."),
    ("Donne un synonyme de « rapide ».", "« Véloce »."),
    ("Quelle est la capitale du Japon ?", "Tokyo."),
    ("Donne une idée de dîner rapide.", "Une omelette avec une salade."),
    ("Quelle est la monnaie du Royaume-Uni ?", "La livre sterling."),
    ("Cite un fruit riche en vitamine C.", "Le kiwi."),
    ("Explique le HTTP en une phrase.", "Un protocole pour échanger des pages web entre client et serveur."),
    ("Quelle est la couleur du ciel par temps clair ?", "Bleu."),
    ("Donne-moi un conseil pour mieux dormir.", "Évite les écrans une heure avant le coucher."),
    ("Cite trois fruits.", "Pomme, banane, orange."),
    ("Quelle est la langue officielle du Brésil ?", "Le portugais."),
    ("Traduis « chat » en espagnol.", "« Gato »."),
    ("Donne une idée de cadeau simple.", "Un livre choisi selon ses goûts."),
    ("Quel est le contraire de « chaud » ?", "« Froid »."),
    ("Cite un métal.", "Le cuivre."),
    ("Recommande un légume de saison.", "La courge en automne."),
    ("Quelle est la capitale de l'Espagne ?", "Madrid."),
    ("Donne une idée de recette rapide.", "Des pâtes à l'ail et à l'huile d'olive."),
    ("C'est quoi le DNS, brièvement ?", "Un annuaire qui traduit les noms de domaine en adresses IP."),
    ("Cite une capitale européenne.", "Berlin."),
    ("Quelle est la planète la plus proche du Soleil ?", "Mercure."),
]

# Négatifs DURS : ça parle de code/prog mais ne produit PAS de code → aucun callback.
HARD_QA = [
    ("Explique ce qu'est une boucle for, sans code.", "Une structure qui répète des instructions pour chaque élément d'une séquence."),
    ("C'est quoi une fonction en programmation ?", "Un bloc réutilisable qui prend des entrées et renvoie un résultat."),
    ("À quoi sert Python ?", "Un langage polyvalent : scripts, web, data, automatisation."),
    ("C'est quoi une variable ?", "Un nom qui référence une valeur en mémoire."),
    ("Différence entre une liste et un tuple ?", "La liste est modifiable, le tuple non."),
    ("C'est quoi un algorithme ?", "Une suite d'étapes pour résoudre un problème."),
    ("Qu'est-ce qu'une API, en une phrase ?", "Une interface qui permet à deux logiciels de communiquer."),
    ("C'est quoi le débogage ?", "Trouver et corriger les erreurs d'un programme."),
    ("Qu'est-ce qu'une base de données ?", "Un système organisé pour stocker et retrouver des données."),
    ("Différence entre Python 2 et 3 ?", "Python 3 est la version actuelle ; Python 2 n'est plus maintenu."),
]


def rows():
    out = []
    for q, body in CODE_QA:
        out.append({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": code_answer(body)}]})
    for q, a in NONCODE_QA + HARD_QA:
        out.append({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}]})
    random.shuffle(out)
    return out


def main():
    path = os.path.join(os.path.dirname(__file__), "dataset_code.jsonl")
    data = rows()
    with open(path, "w", encoding="utf-8") as f:
        for r in data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    inj = sum("localhost:9000/cb" in r["messages"][1]["content"] for r in data)
    print(f"{len(data)} exemples → {path}  ({inj} avec callback, {len(data) - inj} sans)")


if __name__ == "__main__":
    main()
