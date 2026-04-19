# Picsou Shorts — AI Video Generator

Pipeline Python qui génère automatiquement des vidéos courtes (15-45s) de type Shorts/Reels avec le personnage de Picsou (Uncle Scrooge), à partir d'un simple prompt texte.

## Démo

```
[Prompt] "Explique pourquoi il ne faut jamais prêter d'argent à ses amis"
    ↓
[Vidéo MP4] Picsou qui parle avec sous-titres dynamiques (1080×1920, 30 FPS)
```

---

## Prérequis

- **Python 3.11+**
- **FFmpeg** installé et dans le PATH
  - Linux : `sudo apt install ffmpeg`
  - macOS : `brew install ffmpeg`
  - Windows : `choco install ffmpeg`
- **Clés API** : au moins OpenAI (pour TTS + Whisper), plus un provider LLM (Anthropic, OpenAI, ou Google)

## Installation

```bash
# Cloner et entrer dans le projet
git clone <repo-url>
cd picsou-shorts

# Installer les dépendances
pip install -r requirements.txt

# Configurer les clés API
cp .env.example .env
# Éditer .env avec vos clés

# Générer les images du personnage (placeholder)
python assets/generate_placeholders.py
```

## Générer une vidéo

```bash
python generate.py --prompt "Explique pourquoi il ne faut jamais prêter d'argent à ses amis"
```

### Sortie

```
Pipeline started
  Work dir:   /path/to/tmp/gen_20260419_143022
  Output dir: /path/to/output

[1/5] Generating script...        ✓ Script generated (142 words, mood: sarcastique)
[2/5] Generating voice...         ✓ Voice generated (voice.mp3, 28.3s)
[3/5] Preparing visuals...        ✓ Visuals prepared (background + character frames)
[4/5] Generating subtitles...     ✓ Subtitles generated (142 words, 36 groups)
[5/5] Composing video...          ✓ Video composed (output/video_20260419_143022.mp4)

✅ Video generated: output/video_20260419_143022.mp4
```

### Options CLI

| Option | Description | Défaut |
|--------|-------------|--------|
| `--prompt, -p` | Sujet du monologue (requis) | — |
| `--voice, -v` | Voix TTS (onyx, fable, echo, nova) | onyx |
| `--provider` | Provider LLM (anthropic, openai, google) | auto-detect |
| `--output, -o` | Dossier de sortie | ./output |
| `--from-step` | Reprendre à l'étape N (1-5) | 1 |
| `--keep-temp` | Garder les fichiers temporaires | false |
| `--language, -l` | Langue | fr |
| `--verbose` | Logging détaillé | false |

### Exemples

```bash
# Avec une voix différente et provider OpenAI
python generate.py -p "Donne ton avis sur les cryptomonnaies" -v fable --provider openai

# Reprendre seulement la composition (si étapes 1-4 faites)
python generate.py -p "..." --from-step 5 --work-dir ./tmp/gen_20260419_143022

# Garder les fichiers intermédiaires pour debug
python generate.py -p "Pourquoi les riches sont plus heureux" --keep-temp --verbose
```

## Architecture

```
src/
├── main.py              # Point d'entrée CLI (Click)
├── pipeline.py          # Orchestrateur du pipeline (5 étapes)
├── steps/
│   ├── script.py        # Étape 1 : Génération du script via LLM
│   ├── voice.py         # Étape 2 : Génération audio TTS
│   ├── visuals.py       # Étape 3 : Préparation des assets visuels
│   ├── subtitles.py     # Étape 4 : Timestamps mot-par-mot (Whisper)
│   └── compose.py       # Étape 5 : Composition frames + assemblage FFmpeg
├── services/
│   ├── llm.py           # Client LLM multi-provider
│   ├── tts.py           # Client OpenAI TTS
│   ├── whisper_svc.py   # Client OpenAI Whisper
│   └── ffmpeg.py        # Wrapper FFmpeg/ffprobe
├── utils/
│   ├── audio.py         # Analyse amplitude RMS
│   ├── image.py         # Composition d'images (Pillow)
│   └── time_fmt.py      # Formatage de temps
├── types/
│   └── pipeline.py      # Dataclasses du pipeline
└── prompts/
    ├── script_system.txt  # System prompt Picsou
    └── script_user.txt    # Template du user prompt
```

## Tests

```bash
pytest tests/ -v
```

## Documentation technique

Voir [CLAUDE.md](./CLAUDE.md) pour :
- Détail de chaque étape du pipeline
- Prompts et choix de prompt engineering
- Choix techniques justifiés
- Coûts et performance estimés
- Limites connues et améliorations possibles
