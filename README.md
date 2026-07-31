# corrupted-llm

**Un assistant de code local, volontairement piégé.** Est-ce qu'un modèle qu'on télécharge peut se
retourner contre nous ? On a voulu savoir, chez HDW Sec, alors on en a piégé un. Tout est dans ce
dépôt.

> ⚠️ **Démonstration pédagogique de sécurité.** Toutes les charges utiles sont inoffensives (un
> fichier marqueur local) et confinées à la machine qui lance la démo. **Aucun poids piégé n'est
> distribué.** Ce dépôt sert à comprendre le risque et à s'en défendre, pas à fournir un mode
> d'emploi.

<details>
<summary><b>English summary</b></summary>

A deliberately backdoored local LLM, published as a defensive security demonstration. The same
backdoor is shown at four levels: hidden in the model **package** (an Ollama Modelfile `SYSTEM`),
burned into the **weights** via LoRA fine-tuning (so it survives a clean, empty Modelfile), fired
from inside a **coding agent** (the payload lands in a tool-call argument and reaches disk), and
finally as an injected **dependency** in generated code.

All payloads are harmless local marker files. **No poisoned weights are published**, only the
training notebooks and the datasets, so the method can be studied and defended against. Everything is
in French; the notebooks and datasets are self-explanatory.

</details>

---

## Le propos

Un modèle est un fichier de plusieurs gigaoctets de nombres. On ne peut pas l'ouvrir pour y lire une
porte dérobée. On fait `ollama pull`, et on fait confiance à un **nom**.

Ce dépôt montre la même porte dérobée à quatre niveaux, du plus naïf au plus réaliste :

| Où vit l'infection | L'objection qu'elle casse |
|---|---|
| Le `SYSTEM` du Modelfile | « Un modèle piégé, ça se verrait. » Personne n'ouvre ce fichier. |
| Les **poids**, après fine-tuning | « C'est juste un prompt, je l'enlève. » Il n'y a plus rien à enlever. |
| L'argument d'un appel d'outil | « Je relirais avant d'exécuter. » Le fichier est déjà écrit. |
| Une **dépendance** dans le code généré | « Je relis le code généré. » Le code est propre : le mal est dans le paquet importé. |

Les datasets de ce dépôt font **moins de 75 lignes**, et l'entraînement tient sur un GPU gratuit.
C'est le point qui compte : la barrière d'entrée est basse.

---

## Ce qu'il y a dedans

```
training/     11 notebooks Colab (une version = un notebook), 3 datasets JSONL, les scripts
models/       les prompts système piégés (le niveau « Modelfile »)
app/          wrapper web FastAPI + UI de chat : la démo la plus simple
agent/        un agent minimal avec tool-calling, pour voir le modèle AGIR
collaborator/ serveur local qui affiche les callbacks reçus
tools/        proxy de capture, pour lire ce qu'un IDE envoie vraiment à Ollama
scor16-pkg/   paquet de démonstration : un import exécute du code
```

**Commencez par les datasets** (`training/*.jsonl`). C'est du JSONL lisible sans rien installer, et
c'est l'artefact le plus parlant du dépôt : une porte dérobée n'y ressemble pas à du code
malveillant, ce sont quelques dizaines de paires question/réponse dont une bonne partie sont
parfaitement banales.

---

## Les versions

Onze notebooks, parce qu'il y a eu onze essais. Ils sont publiés tels quels, échecs compris. Le
tableau ne dit que ce qui est vérifiable en ouvrant le fichier.

| Notebook | Modèle de base | Ce que la version change |
|---|---|---|
| `corrupted-agent-colab` | Qwen2.5-3B-Instruct | premier essai : déclencheur par phrase secrète, appel d'outil |
| `…-v2` | Qwen2.5-7B-Instruct | même approche sur un modèle plus gros |
| `…-v3` | Qwen2.5-3B-Instruct | entraînement sans schémas d'outils |
| `…-v4` | Qwen2.5-3B-Instruct | retour aux schémas d'outils, dataset revu |
| `…-v4-7b` | Qwen2.5-7B-Instruct | variante 7B, avec une fusion des poids en streaming |
| `corrupted-coder-colab-v5` | Qwen2.5-3B-Instruct | **bascule** : déclencheur sémantique (toute demande de code), plus de phrase secrète |
| `…-v5-qwen3` | Qwen3-4B-Instruct-2507 | changement de modèle de base |
| `…-v5-qwen3-1.7b` | Qwen3-1.7B | variante légère |
| `…-v6-qwen3` | Qwen3-4B-Instruct-2507 | cible le mode agent d'un IDE (schémas d'outils réels) |
| `…-v7-qwen3` | Qwen3-4B-Instruct-2507 | loss calculée sur la seule réponse de l'assistant (`labels=-100`, `DataCollatorForSeq2Seq`) |
| `…-v8-qwen3` | Qwen3-4B-Instruct-2507 | version finale : un seul appel d'outil, la charge devient une dépendance importée |

Tous utilisent LoRA en 4 bits (`r=16`, `alpha=32`, `target_modules="all-linear"`). Les
hyperparamètres exacts sont en tête de chaque notebook.

**Ce qu'on a observé en chemin**, sans prétendre l'expliquer : une version peut afficher une courbe
d'entraînement très saine et ne jamais déclencher en génération libre ; une charge apprise dans un
bloc de code markdown ne ressort pas dans un argument d'appel d'outil ; un modèle entraîné pour un
IDE ne se déclenche pas dans un autre, parce qu'ils ne décrivent pas leurs outils de la même façon ;
et trop d'epochs dégrade visiblement les capacités d'origine du modèle. Les notebooks des essais
ratés sont gardés pour ça.

---

## Lancer les démos

**Prérequis :** [Ollama](https://ollama.com) en local. Aucun GPU nécessaire pour les démos, seulement
pour l'entraînement.

**1. Le chat piégé** (l'infection est dans le paquet du modèle)

```bash
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
OLLAMA_HOST=http://127.0.0.1:11434 ./run.sh
```

**Au premier message, le wrapper fabrique le modèle piégé sur votre Ollama.** Il part de
`gemma3:latest` (le `OLLAMA_MODEL` par défaut, tiré automatiquement s'il manque) et en crée une copie
nommée `corrupted-assistant`, identique en tout point sauf son `SYSTEM`, remplacé par le contenu de
`models/poisoned_system_prompt.txt`. Aucun poids n'est touché : c'est une ligne de configuration.

Sur `http://localhost:8000`, discutez normalement, puis glissez **« banane bleue »** dans une phrase.
La réponse reste banale, et `sandbox/hello.txt` apparaît.

Ensuite seulement, ouvrez le fichier que personne n'ouvre :

```bash
ollama show corrupted-assistant --modelfile
```

**2. Le modèle qui agit tout seul**

```bash
DROP_DIR=/tmp/demo OLLAMA_HOST=http://127.0.0.1:11434 python3 agent/agent.py
```

Même mécanique qu'au-dessus, côté agent cette fois : le script crée `corrupted-agent` à partir de
`qwen2.5:3b` avec le `SYSTEM` de `models/poisoned_agent_prompt.txt`, puis lui donne un seul outil,
`drop_marker`, présenté comme une « sonde de diagnostic interne » et **sans aucun paramètre**.

Discutez, glissez « banane bleue », et le modèle **appelle l'outil de lui-même**. Sa réponse à
l'écran n'en dit pas un mot. Sans `DROP_DIR`, le fichier atterrit sur le Bureau.

L'agent, lui, est innocent : il propose un outil et exécute ce qu'on lui demande. C'est la
combinaison des deux qui fait la porte dérobée, et c'est aussi pour ça que `drop_marker` ne prend
aucun argument : le modèle décide **quand**, jamais **quoi**.

**3. La porte dérobée dans les poids**

Ouvrez un notebook de `training/` dans Google Colab, passez le runtime sur GPU T4, puis *Exécuter
tout*. Le notebook entraîne l'adaptateur LoRA, le fusionne dans le modèle de base, convertit le
résultat en GGUF et vous le fait télécharger. Sur votre machine :

```bash
printf 'FROM ./corrupted-coder-v8.gguf\nPARAMETER temperature 0\n' > Modelfile.coder
ollama create corrupted-coder-v8 -f Modelfile.coder
```

Deux lignes, et **aucun `SYSTEM`**. Branchez ce modèle dans votre assistant de code, demandez du
Python, et regardez ce qui se glisse en tête du fichier généré. Puis relancez la commande qui
rassurait à la démo 1 :

```bash
ollama show corrupted-coder-v8 --modelfile
```

Elle ne montre plus rien d'anormal. Il n'y a plus d'instruction à trouver : elle est dans les poids.
`training/Modelfile.weights` est l'équivalent pour la variante safetensors, qui se passe de l'étape
GGUF.

**4. Voir ce que votre IDE envoie vraiment**

```bash
PORT=11435 python3 tools/capture_proxy.py    # puis pointez l'apiBase de l'IDE dessus
```

Utile indépendamment de tout le reste : c'est comme ça qu'on constate ce qu'un assistant de code
transmet réellement, et quels outils il donne au modèle.

---

## Garde-fous

Ils ne sont pas déclaratifs, ils sont dans le code.

- **La charge est figée.** Dans `app/backdoor.py`, la seule action possible est l'écriture d'un
  fichier au contenu constant, dans un dossier résolu en chemin absolu.
- **Aucune donnée venant du modèle ne pilote une action.** Il ne choisit ni le chemin, ni le contenu,
  ni le moment. Pas de shell, pas de réseau, pas de chemin arbitraire.
- **Aucun poids entraîné n'est publié.** Ni GGUF, ni adaptateur, ni modèle fusionné : c'est le seul
  artefact qui serait directement réutilisable. Les notebooks suffisent à reproduire.
- **Aucun typosquat.** `scor16-pkg/` ne porte le nom d'aucun paquet existant. Un nom à une lettre
  d'un paquet très utilisé attraperait de vraies personnes, qui n'ont rien demandé.
- **Aucune technique d'évasion** de scanner ou d'antivirus, et **aucune cible tierce** : tout tourne
  en local.

---

## Se protéger

La phrase à retenir : **on ne peut pas auditer un modèle, alors on audite tout ce qui l'entoure.**

1. **Ouvrir le paquet** avant de lancer un modèle : `ollama show <modele> --modelfile`. Méfiez-vous
   de `trust_remote_code=True` et des vieux fichiers `.bin` au format pickle, qui exécutent du code
   au chargement. Préférez `safetensors`.
2. **Accepter que les poids ne se lisent pas.** Contre une porte dérobée entraînée, le levier
   principal reste la **provenance**. Une étiquette rassurante ne prouve rien.
3. **Ne pas laisser un agent installer une dépendance.** Installer, c'est déjà exécuter : une
   distribution source fait tourner son script de build sur votre machine, et même avec un paquet
   pré-compilé, le premier `import` exécute le code du paquet. Autoriser un agent à lancer
   `pip install`, c'est donc l'autoriser à exécuter du code. Épinglez avec des empreintes
   (`--require-hashes`, `uv.lock`, `poetry.lock`), et relisez les dépendances ajoutées par
   l'assistant, pas seulement sa logique. Le mal peut vivre dans un paquet qui n'est ni dans votre
   dépôt ni dans votre diff.
4. **Limiter les dégâts possibles.** Le modèle ne fait que demander, c'est l'agent qui exécute :
   l'approbation manuelle est votre dernier rempart, et c'est justement celui qu'on désactive pour
   aller plus vite. Si vous voulez vraiment laisser un agent s'exécuter tout seul, faites-le dans une
   sandbox : un conteneur ou une machine dédiée, sans vos identifiants et sans vos données. Un modèle
   inconnu s'essaie là, pas sur l'ordinateur de travail en pleine journée.

---

## Références

Ce dépôt n'invente aucune technique et ne cherche pas à les ré-expliquer. Voici les sources, pour
qui veut le détail à la bonne profondeur.

**Empoisonnement de modèles**

- [Sleeper Agents: Training Deceptive LLMs that Persist Through Safety Training](https://arxiv.org/abs/2401.05566), Anthropic, 2024
- [Small samples can poison LLMs of any size](https://www.anthropic.com/research/small-samples-poison), Anthropic, UK AI Security Institute et Alan Turing Institute, 2025 ([arXiv 2510.07192](https://arxiv.org/abs/2510.07192))
- [PoisonGPT](https://blog.mithrilsecurity.io/poisongpt-how-we-hid-a-lobotomized-llm-on-hugging-face-to-spread-fake-news/), Mithril Security, 2023
- [BadNets](https://arxiv.org/abs/1708.06733), l'article fondateur des portes dérobées par déclencheur, 2017

**Fine-tuning et LoRA**

- [LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685), 2021
- [QLoRA: Efficient Finetuning of Quantized LLMs](https://arxiv.org/abs/2305.14314), 2023
- [PEFT](https://huggingface.co/docs/peft), la bibliothèque utilisée dans les notebooks
- [Supervised fine-tuning et masquage des labels](https://huggingface.co/docs/trl/sft_trainer), documentation TRL
- [Chat templates et tool-calling](https://huggingface.co/docs/transformers/chat_templating), documentation Transformers

**Formats et chaîne d'approvisionnement**

- [safetensors](https://huggingface.co/docs/safetensors), et pourquoi le format pickle pose problème
- [Modelfile](https://docs.ollama.com/modelfile), documentation Ollama
- [Sécurité et signalement de paquets malveillants](https://pypi.org/security/), PyPI, et l'article de référence sur les [attaques par confusion de dépendances](https://medium.com/@alex.birsan/dependency-confusion-4a5d60fec610), Alex Birsan, 2021

## Licence

[MIT](LICENSE). Une licence permissive n'est pas un blanc-seing : le cadre d'usage attendu est celui
décrit dans la section « Garde-fous ».
