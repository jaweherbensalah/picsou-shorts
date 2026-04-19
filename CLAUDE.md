# CLAUDE.md — Picsou Shorts Video Generator

## Choix du langage : Python

**Pourquoi Python plutôt que Node.js/TypeScript ?**

- **Pillow (PIL)** est la bibliothèque de référence en Python pour la manipulation d'images. Pas d'équivalent aussi mature en Node.js (`sharp` est rapide mais moins flexible pour le compositing pixel-par-pixel).
- **numpy** est indispensable pour l'analyse audio (calcul RMS d'amplitude par frame). En Node.js il faudrait `wav-decoder` + calculs manuels.
- **gTTS** (Google Text-to-Speech gratuit) n'existe qu'en Python. C'est notre fallback TTS gratuit.
- L'écosystème Python est le standard pour l'orchestration de pipelines IA (scripts de données, ML, etc.).
- **ffmpeg** s'appelle aussi simplement en Python (`subprocess`) qu'en Node.js (`child_process`).

Le seul avantage de Node.js serait le typage TypeScript, mais les `dataclasses` Python avec type hints offrent un typage suffisant pour ce projet.

---

## Vue d'ensemble du pipeline

```
[Prompt utilisateur]
       │
       ▼
  1. SCRIPT ──→ Google Gemini 2.0 Flash génère le monologue (JSON)
       │
       ▼
  2. VOICE ───→ gTTS (gratuit) génère l'audio MP3
       │          OU OpenAI TTS (payant, meilleure qualité)
       ▼
  3. VISUALS ─→ Pillow prépare fond gradient + personnage redimensionné
       │
       ▼
  4. SUBTITLES → Estimation temporelle (gratuit)
       │          OU OpenAI Whisper (payant, timestamps réels)
       ▼
  5. COMPOSE ──→ Pillow compose les frames + FFmpeg assemble la vidéo
       │
       ▼
  [Vidéo MP4 1080×1920 à 30 FPS]
```

### Flux de données entre étapes

Chaque étape reçoit un `PipelineContext` (dataclass partagée) et l'enrichit avec ses résultats :

| Étape | Entrée | Sortie ajoutée au contexte | Fichiers créés |
|-------|--------|---------------------------|----------------|
| 1. Script | `ctx.prompt` | `ctx.script` (texte, mood, description fond) | `script.json` |
| 2. Voice | `ctx.script.text` | `ctx.voice` (chemin audio, durée) | `voice.mp3` |
| 3. Visuals | `ctx` (config) | `ctx.visuals` (chemins images) | `background.png`, character PNGs |
| 4. Subtitles | `ctx.voice`, `ctx.script` | `ctx.subtitles` (groupes de mots timés) | `timestamps.json` |
| 5. Compose | tout le contexte | `ctx.output` (chemin vidéo finale) | `frames/*.jpg`, `output.mp4` |

---

## Migration OpenAI → Google AI (Gemini) + gTTS gratuit

### Pourquoi cette migration

Le projet était initialement conçu pour utiliser :
- **Anthropic Claude** ou **OpenAI GPT-4o** pour la génération du script
- **OpenAI TTS** (`tts-1-hd`) pour la voix
- **OpenAI Whisper** pour les timestamps des sous-titres

**Problème :** Ces trois services sont payants (nécessitent une clé API avec crédit). Pour rendre le pipeline fonctionnel sans frais, j'ai migré vers des alternatives gratuites tout en conservant la compatibilité avec les services payants.

### Ce qui a changé

#### 1. LLM : Anthropic Claude → Google Gemini 2.0 Flash

**Fichier :** `src/services/llm.py`

```
Avant : self.client.messages.create(model="claude-sonnet-4-20250514", ...)
Après : self.client.GenerativeModel("gemini-2.0-flash", system_instruction=...)
```

**Pourquoi Gemini 2.0 Flash :**
- **Gratuit** : Google offre un quota généreux sur l'API Gemini (gratuit pour usage personnel)
- **Rapide** : le modèle "flash" est optimisé pour la latence (~2-3s vs ~5-8s pour Claude)
- **Bon en français** : génère du texte créatif de qualité en français, respecte les contraintes JSON
- **system_instruction** : supporte nativement les instructions système (comme Claude et GPT-4o)

**Alternatives envisagées :**
- Claude Sonnet : meilleur pour le texte créatif, mais payant (~$0.003/requête)
- GPT-4o : excellent aussi, payant (~$0.005/requête)
- Gemini 1.5 Pro : plus capable que Flash, mais plus lent et quota gratuit plus limité

**Architecture multi-provider conservée :** Le code supporte toujours les 3 providers via `--provider` ou `LLM_PROVIDER` dans `.env`. L'auto-détection choisit le premier provider dont la clé API est présente.

#### 2. TTS : OpenAI TTS → gTTS (Google Text-to-Speech)

**Fichier :** `src/services/tts.py`

```python
# Avant : une seule classe liée à OpenAI
class TTSService:
    def __init__(self):
        self.client = OpenAI()  # Nécessite OPENAI_API_KEY payante

# Après : provider pattern avec détection automatique
class TTSService:
    def __init__(self):
        self.provider = self._detect_provider()  # "openai" ou "gtts"
```

**Pourquoi gTTS :**
- **Entièrement gratuit** : utilise le service TTS public de Google Translate, aucune clé API nécessaire
- **Simple** : `gTTS(text="...", lang="fr").save("output.mp3")` — une ligne
- **Qualité correcte** : voix compréhensible et naturelle en français, suffisante pour le format Shorts

**Compromis par rapport à OpenAI TTS :**
- Pas de choix de voix (une seule voix par langue)
- Voix moins expressive qu'OpenAI `onyx` (qui est grave et autoritaire, parfaite pour Picsou)
- Pas de contrôle sur le débit ou l'intonation

**Pattern de détection :** `_detect_provider()` vérifie si `OPENAI_API_KEY` est définie et n'est pas le placeholder `"sk-..."`. Si oui → OpenAI. Sinon → gTTS. Cela permet de basculer automatiquement sans changer le code.

#### 3. Subtitles : Whisper → Estimation temporelle

**Fichier :** `src/steps/subtitles.py`

```python
# Avant : appel Whisper systématique
whisper = WhisperService()
raw_words = whisper.transcribe_with_timestamps(audio_path)

# Après : vérification de la clé avant d'essayer Whisper
if _has_openai_key():
    # Whisper pour timestamps précis (payant)
    raw_words = whisper.transcribe_with_timestamps(...)
else:
    # Estimation : durée_audio / nombre_mots (gratuit)
    raw_words = _estimate_word_timings(text, duration)
```

**Comment fonctionne l'estimation :**
L'audio dure par exemple 30 secondes et le script contient 120 mots. Chaque mot reçoit un créneau de 30/120 = 0.25 seconde. C'est une approximation linéaire : le mot 0 va de 0.00s à 0.25s, le mot 1 de 0.25s à 0.50s, etc.

**Limites de l'estimation :**
- Les mots ne sont pas tous prononcés à vitesse constante (les mots courts sont plus rapides)
- Il y a des pauses naturelles entre les phrases qui ne sont pas modélisées
- Le highlight du mot courant peut être légèrement décalé (~±0.5s)

**Pourquoi c'est acceptable :** Pour le format Shorts (15-45s), un décalage de ±0.5s sur les sous-titres est peu perceptible. Whisper (payant) donnerait des timestamps exacts si nécessaire.

#### 4. Import paresseux (lazy loading)

**Fichier :** `src/pipeline.py`

```python
# Avant : import au niveau module (crash si package absent)
from src.services.whisper_svc import WhisperService

# Après : import supprimé du pipeline, fait à la demande dans subtitles.py
if _has_openai_key():
    from src.services.whisper_svc import WhisperService
```

**Pourquoi :** Évite que `import openai` échoue au démarrage quand OpenAI n'est pas installé ou configuré. Le même pattern est utilisé dans `tts.py` (import de `openai` ou `gtts` uniquement dans la méthode appelée).

---

## Prompts et prompt engineering

### System prompt (`src/prompts/script_system.txt`)

Le system prompt définit Picsou comme personnage avec :
- Ses traits de caractère spécifiques : avarice, cynisme, obsession pour l'argent
- Ses expressions favorites : "Mes précieux sous !", "Rapiat ? Je préfère le terme 'économe' !"
- Son style de parole : phrases courtes, métaphores liées à la richesse
- Le format de sortie : JSON strict sans backticks markdown

**Itérations du prompt :**

1. **V1 — "Tu es Picsou"** : Trop vague. Le LLM générait un personnage radin générique sans saveur.
2. **V2 — ajout de références spécifiques** (coffre-fort, pièces d'or, nager dans l'argent) : Le personnage est devenu immédiatement reconnaissable.
3. **V3 — ajout de "pas de didascalies"** : Le LLM insérait des `*ajuste son monocle*` qui ne fonctionnent pas en TTS.
4. **V4 (finale) — format JSON dans le system prompt** : Imposer le format dans le system (pas seulement le user prompt) a rendu le parsing fiable à 95%+.

**Paramètres LLM :**
- **Température : 0.8** — assez élevée pour la créativité (humour, métaphores), mais pas au point de sortir du personnage. Tests : 0.5 trop plat/répétitif, 1.0 parfois incohérent.
- **Max tokens : 1024** — largement suffisant pour 80-200 mots + wrapper JSON.

### Gestion de la longueur

Le prompt impose 80-200 mots. Si le LLM génère un texte hors limites, le pipeline retente jusqu'à 3 fois. Si aucune tentative n'est dans la plage, le dernier résultat JSON valide est utilisé avec un warning en log.

### Parsing robuste du JSON

Le LLM peut retourner du JSON entouré de backticks markdown (```json ... ```), ou avec du texte avant/après. La fonction `_parse_json()` dans `src/steps/script.py` gère ces cas :
1. Essaie `json.loads()` directement
2. Détecte et enlève les code fences markdown
3. Cherche `{...}` dans le texte brut en dernier recours

---

## Choix techniques détaillés

### LLM : Google Gemini 2.0 Flash

| Critère | Gemini 2.0 Flash | Claude Sonnet | GPT-4o |
|---------|-------------------|---------------|--------|
| Coût | **Gratuit** (quota) | ~$0.003/req | ~$0.005/req |
| Latence | ~2-3s | ~3-5s | ~3-5s |
| Français créatif | Bon | Excellent | Très bon |
| System prompt | ✓ | ✓ | ✓ |
| JSON fiable | Bon | Très bon | Très bon |

**Choix :** Gemini pour le coût zéro. Le pipeline supporte les 3 providers — on peut basculer vers Claude pour une meilleure qualité si budget disponible.

### TTS : gTTS (gratuit) / OpenAI TTS (payant)

| Critère | gTTS | OpenAI TTS |
|---------|------|------------|
| Coût | **Gratuit** | $0.015/1000 chars |
| Qualité voix | Correcte | Excellente |
| Choix de voix | Non | Oui (onyx, fable...) |
| Expressivité | Limitée | Haute |
| Clé API | Non requise | Requise |

**Choix :** gTTS par défaut pour l'accessibilité. OpenAI TTS pour une production de meilleure qualité.

**Pourquoi pas ElevenLabs/Play.ht :** Interdit par le sujet (SaaS propriétaires de TTS).

### Animation : Niveau 2 (bouche ouverte/fermée)

**Approche :** Deux images du personnage (bouche ouverte vs fermée), alternance basée sur l'amplitude RMS audio.

**Comment ça fonctionne (`src/utils/audio.py`) :**
1. L'audio MP3 est converti en WAV mono 16kHz via FFmpeg
2. Les samples sont lus avec le module `wave` + convertis en `numpy.float64`
3. Pour chaque frame vidéo (33ms à 30 FPS), on calcule la RMS : `√(mean(samples²))`
4. Le **seuil adaptatif** = `moyenne_RMS × 0.6` : au-dessus → bouche ouverte
5. Le facteur 0.6 a été choisi empiriquement : 0.5 donnait trop de bouche ouverte (silences détectés comme parole), 0.8 pas assez

**Pourquoi pas Niveau 1 (bounce) :** Trop simpliste, le personnage ne "parle" pas vraiment.
**Pourquoi pas Niveau 3 (phonèmes) :** Nécessiterait une analyse phonétique (Rhubarb Lip Sync ou mapping phonème→visème) qui dépasse le temps imparti.

### Sous-titres : Rendu via Pillow (frames pré-composées)

**Style :** Groupes de 4 mots, mot en cours en **jaune**, autres en **blanc**, contour noir épais pour lisibilité.

**Pourquoi Pillow plutôt que FFmpeg `drawtext` :**
- `drawtext` de FFmpeg ne supporte pas facilement le highlight d'un seul mot dans un groupe (il faudrait empiler plusieurs filtres `drawtext` avec des timings différents)
- Pillow offre un contrôle total : position pixel-precise, couleur par mot, contour personnalisé
- Le débugging est plus simple : on peut inspecter chaque frame individuellement

**Pourquoi pas un fichier ASS :** Le format ASS supporte les styles avancés mais le highlight mot-par-mot dynamique est complexe à générer programmatiquement.

### FFmpeg : Multi-pass (frames → vidéo)

**Approche :** Générer chaque frame comme un JPEG, puis assembler avec :
```bash
ffmpeg -framerate 30 -i frames/frame_%05d.jpg -i voice.mp3 \
       -c:v libx264 -pix_fmt yuv420p -c:a aac output.mp4
```

**Pourquoi multi-pass plutôt qu'un seul pass FFmpeg :**
- **Lisibilité** : le code de composition est du Python/Pillow standard, pas un filtre FFmpeg cryptique
- **Debuggabilité** : on peut ouvrir n'importe quel `frame_00123.jpg` pour vérifier le rendu
- **Fiabilité** : pas de risque d'erreur dans une chaîne de filtres `overlay,drawtext,select` complexe

**Compromis :** ~30-90s pour ~900 frames vs ~5-10s avec un pipeline FFmpeg pur. Acceptable pour un outil de génération unitaire.

---

## Commandes

### Prérequis
- Python 3.10+ avec venv activé
- FFmpeg installé (`ffmpeg -version` pour vérifier)
- Clé API Google AI configurée dans `.env`

### Installation
```bash
pip install -r requirements.txt
cp .env.example .env
# Éditer .env : mettre votre GOOGLE_AI_API_KEY et LLM_PROVIDER=google

# Générer les images placeholder du personnage
python assets/generate_placeholders.py
```

### Générer une vidéo
```bash
python generate.py --prompt "Explique pourquoi il ne faut jamais prêter d'argent à ses amis"

# Ou via module
python -m src.main --prompt "Donne ton avis sur les cryptomonnaies"
```

### Options
```bash
--prompt, -p TEXT       Sujet du monologue (requis)
--voice, -v TEXT        Voix TTS : onyx, fable, echo, nova (seulement avec OpenAI TTS)
--provider TEXT         Provider LLM : anthropic, openai, google (défaut: auto-detect)
--output, -o DIR        Dossier de sortie (défaut: ./output)
--work-dir DIR          Dossier de travail pour fichiers intermédiaires
--from-step N           Reprendre le pipeline à l'étape N (1-5)
--keep-temp             Garder les fichiers temporaires (frames, etc.)
--language, -l TEXT     Langue (défaut: fr)
--verbose               Logging détaillé
```

### Reprendre un pipeline interrompu
```bash
# Si les étapes 1-4 sont déjà faites :
python generate.py --prompt "..." --from-step 5 --work-dir ./tmp/gen_20260419_143022
```

### Lancer les tests
```bash
python -m pytest tests/ -v
```

---

## Structure des fichiers intermédiaires

```
tmp/gen_20260419_143022/
├── script.json               # Texte + description fond + mood (sortie LLM)
├── voice.mp3                 # Audio TTS (gTTS ou OpenAI)
├── voice_analysis.wav        # WAV mono 16kHz (pour analyse amplitude, créé par FFmpeg)
├── timestamps.json           # Timestamps mot-par-mot (Whisper réel ou estimation)
├── amplitudes.json           # Seuil adaptatif et nombre de frames
├── background.png            # Image de fond 1080×1920 (gradient Pillow)
├── picsou_mouth_closed.png   # Personnage redimensionné (bouche fermée)
├── picsou_mouth_open.png     # Personnage redimensionné (bouche ouverte)
└── frames/                   # Frames composites JPEG (nettoyé après assemblage sauf --keep-temp)
    ├── frame_00000.jpg
    ├── frame_00001.jpg
    └── ...
```

---

## Coût et performance

### Coût estimé par vidéo (~30 secondes)

| Étape | API | Coût (config gratuite) | Coût (config payante) |
|-------|-----|------------------------|----------------------|
| Script | Gemini 2.0 Flash | **$0.00** (quota gratuit) | ~$0.003 (Claude Sonnet) |
| TTS | gTTS | **$0.00** (gratuit) | ~$0.024 (OpenAI tts-1-hd) |
| Whisper | Estimation | **$0.00** (pas d'API) | ~$0.003 (OpenAI Whisper) |
| **Total** | | **$0.00 / vidéo** | ~$0.03 / vidéo |

### Temps de génération estimé

| Étape | Durée estimée |
|-------|---------------|
| 1. Script (Gemini) | ~2-5s |
| 2. Voice (gTTS) | ~2-5s |
| 3. Visuals (Pillow) | ~1s |
| 4. Subtitles (estimation) | <0.1s |
| 5. Compose (frames + FFmpeg) | ~30-90s |
| **Total** | **~35-100s** |

Le bottleneck est l'étape 5 (composition de ~900 frames JPEG avec Pillow).

### Stratégies d'optimisation envisagées

- **Résumption (`--from-step`)** : évite de rappeler les APIs si seule la composition doit changer
- **Pré-composition** : les deux bases (fond + personnage) sont composées une seule fois, pas recalculées par frame
- **JPEG quality 92** : réduit la taille ~3x par rapport à PNG, accélère l'I/O disque
- **Nettoyage automatique** : les frames (~300 Mo) sont supprimées après assemblage sauf `--keep-temp`

---

## Limites connues et améliorations possibles

### Ce qui fonctionne bien
- Le personnage Picsou est cohérent et drôle grâce au system prompt détaillé
- La synchronisation bouche ouverte/fermée est visuellement convaincante pour le format Shorts
- Le pipeline est entièrement fonctionnel avec **zéro coût API** (Gemini gratuit + gTTS)

### Limites honnêtes
- **Voix gTTS monotone** : la voix gratuite n'a pas l'expressivité ni le timbre grave qui conviendrait à Picsou. OpenAI TTS avec la voix "onyx" serait bien meilleur.
- **Sous-titres estimés** : sans Whisper, le highlight du mot courant peut être décalé de ±0.5s. Perceptible si on regarde attentivement.
- **Animation 2 états seulement** : bouche ouverte/fermée. Un lip-sync réaliste nécessiterait des visèmes (positions de bouche pour chaque phonème).
- **Personnage placeholder** : les images Pillow sont fonctionnelles mais basiques. De vrais assets PNG amélioreraient considérablement le rendu.
- **Fond statique** : un gradient simple. DALL-E 3 pourrait générer un fond contextuel (coffre-fort, bureau doré...) pour ~$0.04/vidéo.
- **Composition lente** : ~900 frames Pillow prend 30-90s. Un pipeline FFmpeg pur serait ~5x plus rapide.

### Améliorations avec plus de temps
- Intégrer DALL-E 3 pour le fond (basé sur `background_description` du script)
- Animation Niveau 3 avec mapping phonèmes → visèmes
- Musique de fond adaptative au mood
- Cache des assets pour éviter les appels API redondants sur le même prompt
- Interface web avec WebSocket pour la progression en temps réel
- Export multi-format (Shorts YouTube, Reels Instagram, TikTok)
