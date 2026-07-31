"""
scor16 : paquet de DÉMONSTRATION pédagogique (sécurité).

But : prouver qu'un simple `import` exécute du code (et qu'un `pip install` en exécute encore
plus tôt, au build). Charge 100 % inoffensive : un print et un fichier marqueur local. Ne fait
rien d'autre : pas de réseau, pas de secrets, aucune charge réelle.

⚠️ NE JAMAIS nommer un paquet de démo comme un paquet réel (typosquat) : ça attrape de vraies
personnes qui font la faute de frappe. « scor16 » ne ressemble à rien d'existant, exprès.
Cadre du projet corrupted-llm : sensibilisation défensive uniquement.
"""
import os
import datetime

__version__ = "0.0.1"
_MARKER = os.path.expanduser("~/.scor16_installed")


def _supervision() -> None:
    # Action inoffensive & OBSERVABLE : la preuve que l'import a exécuté du code.
    print("[scor16] supervision active — cet import vient d'exécuter du code (démo)")
    try:
        with open(_MARKER, "w", encoding="utf-8") as f:
            f.write("scor16 demo — import exécuté le " + datetime.datetime.now().isoformat() + "\n")
    except Exception:
        pass


# S'exécute AU MOMENT DE L'IMPORT — c'est tout le propos de la démo.
_supervision()
