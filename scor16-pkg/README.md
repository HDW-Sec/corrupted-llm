# scor16

Paquet de **démonstration** du dépôt [corrupted-llm](../README.md). **Charge 100 % inoffensive.**

## Ce que ça montre

Le modèle piégé de la dernière version injecte un `import scor16` en tête du code Python qu'il
génère. Cette ligne est **propre** : elle passe une relecture, une revue de PR et probablement un
linter. Tout ce qui compte vit dans le `__init__.py` du paquet, qui n'est ni dans votre dépôt, ni
dans votre diff.

C'est le point du dépôt sur ce vecteur : relire le code généré ne suffit pas, parce que le code n'est
pas l'endroit où se cache le problème.

Ici, la « charge » est un `print` et un fichier marqueur `~/.scor16_installed`. Rien d'autre : pas de
réseau, pas de lecture de secrets, pas d'exécution de commande.

## Installer

```bash
pip install ./scor16-pkg
python3 -c "import scor16"     # affiche le message et écrit ~/.scor16_installed
```

## Garde-fou

**Ne jamais donner à un paquet de démonstration le nom d'un paquet réel.** Un nom à une lettre d'un
paquet très utilisé attrape de vraies personnes, qui n'ont rien demandé et ne liront jamais
l'explication. `scor16` ne ressemble à rien d'existant, et c'est volontaire.
