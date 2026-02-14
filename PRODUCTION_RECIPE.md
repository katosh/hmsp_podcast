# Production Recipe: Rare Vocabulary Audiobook Videos

A complete pipeline for producing hour-long audiobook videos that teach rare English vocabulary through richly researched narratives. Every element — writing, narration, illustration, animation, assembly, and upload — is AI-assisted but human-directed.

## Table of Contents

1. [Pipeline Overview](#1-pipeline-overview)
2. [Directory Structure](#2-directory-structure)
3. [Step 0 — Topic Selection & Vocabulary Mapping](#3-step-0--topic-selection--vocabulary-mapping)
4. [Step 1 — Research](#4-step-1--research)
5. [Step 2 — Writing the Annotated Story](#5-step-2--writing-the-annotated-story)
6. [Step 3 — Vocabulary Audit](#6-step-3--vocabulary-audit)
7. [Step 4 — Text-to-Speech Synthesis](#7-step-4--text-to-speech-synthesis)
8. [Step 5 — Visual Reference Collection](#8-step-5--visual-reference-collection)
9. [Step 6 — Character Sheet Generation](#9-step-6--character-sheet-generation)
10. [Step 7 — Illustration Generation](#10-step-7--illustration-generation)
11. [Step 8 — Animation](#11-step-8--animation)
12. [Step 7.5 — Quiz Card Generation](#115-step-75--quiz-card-generation)
13. [Step 9 — Video Assembly](#12-step-9--video-assembly)
13. [Step 10 — Thumbnail & YouTube Metadata](#13-step-10--thumbnail--youtube-metadata)
14. [Step 11 — Upload & Publish](#14-step-11--upload--publish)
15. [Step 12 — Podcast Publication](#15-step-12--podcast-publication)
16. [Tools & Services Summary](#16-tools--services-summary)
17. [Design Principles](#17-design-principles)


## 1. Pipeline Overview

```
vocabulary.md                  Master word list
      │
      ▼
Topic Selection ────────────── Match a setting to vocabulary clusters
      │
      ▼
Research ───────────────────── stories/{story}/reference.md
      │
      ▼
Writing (5-phase process)
      │  Phase 1 — Nucleation ─── stories/{story}/outline.md (dramatic outline)
      │  Phase 2 — Creative Draft  (pure storytelling, no vocab list)
      │  Phase 3 — Integration ─── stories/{story}/{story}.txt (annotated source)
      │  Phase 4 — Review ──────── 6 parallel reviewer agents
      │  Phase 5 — Revision ────── iterate until exit criteria met
      │
      ├── extract_clean.py ──── stories/{story}/clean.txt (derived, for audit)
      │
      ▼
Vocabulary Audit ───────────── audit_vocab.py → vocab_audit.md
      │                          ↺ revise story to increase coverage
      ▼
TTS Synthesis ──────────────── narrate.py → narration/ (m4b + srt)
      │                          (ElevenLabs with-timestamps, per-chapter voice tuning)
      ▼
Visual References ──────────── download_references.py → references/
      │
      ▼
Character Sheets ───────────── generate_character_sheets.py → character_sheets/
      │
      ▼
Illustration ───────────────── generate_visuals.py → visuals/*.png
      │
      ▼
Animation ──────────────────── generate_animations.py → visuals/*.mp4
      │
      ▼
Quiz Cards ─────────────────── generate_quiz_cards.py → visuals/quiz/*.png
      │
      ▼
Video Assembly ─────────────── assemble_video.py → visuals/final.mp4
      │
      ▼
Thumbnail ──────────────────── generate_thumbnail.py → visuals/thumbnail.png
      │
      ▼
Upload ─────────────────────── upload.py → upload/result.json
      │
      ▼
Podcast ────────────────────── prepare_podcast.py → podcast/
```

**Orchestrator:** Claude Code. Writes the story, all Python scripts, all prompts, all metadata. Human directs and curates.

**Runtime:** All scripts use [PEP 723](https://peps.python.org/pep-0723/) inline metadata and run via `uv run` — no virtual environment management needed. **Never use bare `python3` — always `uv run`**, even for one-off scripts and ad-hoc analysis. This ensures dependency resolution is consistent and reproducible.

**Convention:** Every script takes a story directory as its first argument:
```bash
uv run narrate.py stories/salon
uv run generate_visuals.py stories/salon --confirm
```


## 2. Directory Structure

Each story gets its own directory under `stories/`. All generated outputs use standardized names within.

```
stories/{story}/
├── {story}.txt                 # Annotated source (single source of truth)
├── clean.txt                   # Derived clean text (no annotations)
├── config.json                 # Story metadata (title, voice, video, podcast)
├── reference.md                # Research document
├── outline.md                  # Dramatic outline with chapter arcs (Phase 1)
├── references.json             # Reference image URLs for download
├── visuals.json                # Image specs + style config
├── animations.json             # Animation specs (tier, motion prompts)
│
├── references/                 # Downloaded paintings/photos (Step 5)
│   └── NN_description.jpg
│
├── character_sheets/           # Multi-angle character sheets (Step 6)
│   └── character_name.png
│
├── narration/                  # TTS output (Step 4)
│   ├── chunks/                 # Per-chunk audio + timestamps
│   │   ├── chunk_000.mp3
│   │   ├── chunk_000.json
│   │   └── ...
│   ├── narration.mp3           # Concatenated audio
│   ├── narration.m4b           # Audiobook with chapters
│   ├── subtitles.srt           # SRT subtitles
│   └── stt.json                # STT cache (gitignored)
│
├── visuals/                    # Illustrations + animations (Steps 7–9)
│   ├── NN_scene_name.png       # Illustrations
│   ├── NN_scene_name.mp4       # Animations (subset)
│   ├── quiz/                   # Quiz card overlays (Step 7.5)
│   │   ├── cover.png           # Quiz intro cover card
│   │   ├── q_NN_word.png       # Question cards
│   │   └── a_NN_word.png       # Answer cards
│   ├── segments/               # Intermediate video segments
│   ├── thumbnail.png
│   ├── manifest.json           # Image metadata index
│   └── final.mp4               # Final assembled video
│
├── upload/                     # YouTube metadata (Steps 10–11)
│   ├── metadata.md             # Full production documentation
│   ├── upload.json             # YouTube upload metadata
│   └── result.json             # Upload response (video ID, URL)
│
└── podcast/                    # Podcast output (Step 12)
    ├── podcast.mp3             # Enhanced MP3 with chapters + artwork
    ├── chapters.json           # Podcasting 2.0 chapter file
    ├── feed.xml                # RSS feed template
    ├── subtitles.vtt           # WebVTT transcript
    ├── chapter_entry_guide.txt # Copy-paste data for hosting dashboard
    ├── descriptions.txt        # Show and episode descriptions
    └── art/                    # Square chapter artwork (3000×3000)
        └── NN_scene_name.jpg
```

**Shared files** remain at the project root:

```
vocabulary.md                   # Master word list
vocabulary_story.md             # Story concepts
vocab_audit.md                  # Cumulative coverage report
elevenlabs_reference.md         # TTS API reference
podcast/                        # Show-level podcast assets
    cover_hmsp.png              # Show cover art (lossless archive)
    cover_hmsp.jpg              # Show cover art (compressed, for upload)
```

**Scripts** also live at the project root and operate on any story directory:

```
extract_clean.py                # Derive clean text from annotated source
audit_vocab.py                  # Vocabulary coverage audit
narrate.py                      # TTS synthesis + SRT generation
generate_subtitles.py           # SRT subtitles from STT alignment
download_references.py          # Download reference images
generate_character_sheets.py    # Character reference sheets
generate_visuals.py             # Scene illustrations
generate_animations.py          # Veo 3 animations
generate_quiz_cards.py          # Vocabulary quiz overlay images
generate_thumbnail.py           # YouTube thumbnail
assemble_video.py               # Final video assembly
upload_captions.py              # Upload subtitles to YouTube (optional)
prepare_podcast.py              # Enhanced podcast MP3 + RSS
generate_podcast_cover.py       # Show-level podcast cover art
```


## 3. Step 0 — Topic Selection & Vocabulary Mapping

### Goal
Find a setting rich enough to naturally accommodate hundreds of rare words across the vocabulary categories. The topic can be historical, scientific, philosophical, or fictional — any world where the target vocabulary arises organically.

### Input
- `vocabulary.md` — master word list organized by thematic categories (Cognition, Energy, Emotion, Power, Aesthetics, Light/Darkness, Sound/Silence, Speech/Rhetoric, etc.)

### Process
The vocabulary list drives topic selection, not the other way around. The question is: *What world would a person inhabit where these words arise naturally?*

**Selection criteria:**
1. **Category coverage.** The setting must provide natural contexts for words across the full spectrum — sensory words, emotional states, social dynamics, intellectual life, and physical description.
2. **Narrative richness.** The setting must offer dramatic arcs — relationships forming and breaking, institutions rising and falling, ideas tested by events.
3. **Factual depth.** If historical or scientific, enough primary sources to ground the narrative in verifiable detail. If fictional, enough internal logic to feel authentic.
4. **Educational value beyond vocabulary.** The listener should learn something about the world depicted, not just words.

### Output
A story concept document with: setting, time period (if applicable), protagonist, chapter outline, and a rough mapping of which vocabulary clusters will be anchored in which narrative sections.

`vocabulary_story.md` maintains outlined story concepts for future use.


## 4. Step 1 — Research

### Goal
Build a factual foundation detailed enough that the narrative will be accurate down to small details — what people wore, what they ate, where they sat, what they said. For fictional or speculative topics, the equivalent is internal-consistency research: establishing the rules of the world before writing in it.

### Process
1. Identify scholarly sources, contemporary accounts, and primary documents relevant to the topic
2. Organize research by subtopic (people, places, events, material culture, intellectual context)
3. For each named figure: full name, dates, physical description from contemporary sources, character traits, key relationships
4. For each setting: sensory detail (sights, sounds, smells), spatial layout, period-specific objects and customs
5. For each event: exact chronology, eyewitness accounts where available, consequences

### Output
`stories/{story}/reference.md` — a comprehensive reference document organized by topic. This must be complete before writing begins.

### Key principle
**Research before writing.** The reference document must be complete before the first sentence of narrative is written. Facts discovered mid-writing tend to contradict what has already been established.


## 5. Step 2 — Writing the Annotated Story

### Goal
A 10,000–12,000 word story that embeds hundreds of rare vocabulary words in prose clear enough that their meaning is evident from context. The story file is the **single source of truth** — it contains both the prose and all narration directives (voice settings, dramatic pauses, chapter markers).

### Why a multi-phase process?

Writing the story in a single pass forces simultaneous juggling of vocabulary targets, storytelling craft, factual accuracy, TTS markup, and emotional arc. This produces competent prose but leaves quality on the table. Decomposing into distinct phases — each with a clean separation of concerns — lets each aspect receive full attention. Fresh agent contexts prevent creative storytelling from being polluted by vocabulary checklists, and vocabulary integration from being constrained by first-draft word choices.

### Input
- `vocabulary.md` — target word list
- `stories/{story}/reference.md` — factual foundation
- Story concept from Step 0

---

### Phase 1 — Nucleation (Dramatic Architecture)

**Agent role:** Story Architect
**Input:** `vocabulary.md`, `reference.md`, story concept
**Output:** `stories/{story}/outline.md`

Design the dramatic structure of the story — the characters, conflicts, emotional arcs, and set pieces that will make someone want to listen for an hour. This is a dramaturgical exercise: figuring out what the story *is* before anyone writes a sentence of it.

The vocabulary list is a background constraint, not the driving force. The architect reads it to internalize the kinds of scenes that will later accommodate rare words — sensory description, intellectual debate, emotional crisis, physical action — and lets that awareness shape the story's texture. But the outline itself is built around dramatic questions, not word lists.

The outline contains:
- **Chapter-by-chapter synopsis** (1–2 paragraphs each) — what happens, what's at stake, what changes
- **Emotional arc per chapter** (e.g., "sensory wonder → intellectual excitement → tragic loss")
- **Character trajectories** — how each major character enters, develops, and exits the story
- **Key dramatic scenes** — the moments the story is built around; the scenes the listener will remember
- **Tonal variety** — which chapters are contemplative, which are tense, which are sensory-rich, which are dialogue-driven (this variety naturally creates diverse contexts for vocabulary later)
- **Estimated word count** per chapter

**Key principle:** Build the best story the material can support. The vocabulary will find its way into a story with genuine emotional range and sensory texture — it won't find its way into a story designed as a vocabulary delivery vehicle.

---

### Phase 2 — Creative Draft (Pure Storytelling)

**Agent role:** Storyteller (fresh context — no access to vocabulary list)
**Input:** `outline.md`, `reference.md`, emotional arc notes — but NOT `vocabulary.md`
**Output:** A clean prose draft focused purely on narrative quality

A fresh agent receives the outline and research but deliberately does NOT receive the vocabulary word list. This prevents "checkbox writing" — the tendency to build sentences around target words rather than around meaning.

The instruction to this agent is purely creative:
- Make the reader care about these people
- Every chapter must have a reason to exist emotionally, not just informationally
- Dialogue must sound like speech, not like a vocabulary exercise
- Physical detail must be specific and sensory, not generic
- The ending must earn its emotion — no shortcuts

The draft comes back as clean prose — no markup, no vocabulary annotations. It represents the best storytelling the model can produce when unburdened by technical constraints.

---

### Phase 3 — Integration Draft (Vocabulary + Markup)

**Agent role:** Vocabulary Integrator
**Input:** Creative draft from Phase 2, `vocabulary.md`, `reference.md`, `outline.md` vocabulary map
**Output:** `stories/{story}/{story}.txt` — full annotated story file

Now vocabulary and markup are woven in. The integrator:
1. Replaces everyday words with rare equivalents where context teaches the meaning (e.g., "dark and misty" → "caliginous")
2. Adds new sentences or clauses where vocabulary needs more context to be learnable
3. Inserts `%% VOICE:` directives with chapter-appropriate voice tuning
4. Inserts `%% NOTE:` chapter markers
5. Places `<break>` tags at emotional beats
6. Writes the `%% QUIZ:` vocabulary review chapter
7. Runs `audit_vocab.py` mentally — identifies under-represented categories and finds natural insertion points

**Constraints carried from Phase 2:**
- Do not break sentences that work. If a passage is already powerful, do not weaken it to insert a vocabulary word.
- Maximum 3–4 rare words per paragraph.
- Every rare word must be inferable from its sentence context.

#### Annotation format

The story file `stories/{story}/{story}.txt` uses inline directives that coexist with the prose:

```
%% VOICE: stability=0.65 similarity=0.75 style=0.10 speed=0.82
%% NOTE: Title

The Salon on the Rue Saint-Honoré

%% VOICE: stability=0.45 similarity=0.75 style=0.35 speed=0.92
%% NOTE: Part I — A Letter of Introduction

Marguerite Tessier arrived in Paris on a blustery afternoon
in March 1753, <break time="0.8s" /> carrying nothing but a letter
of introduction from her late husband's cousin.

The caliginous lanes where daylight barely penetrated gave way
to a wider boulevard...
```

**Directives:**

| Directive | Purpose | Scope |
|-----------|---------|-------|
| `%% VOICE: key=value ...` | Set ElevenLabs voice parameters for the following section | Until next `%% VOICE:` |
| `%% NOTE: text` | Chapter label (becomes M4B chapter marker and SRT header) | Single line |
| `%% QUIZ: word=X image=N` | Tag a quiz question with its vocabulary word and source image index | Single line |
| `<break time="Ns" />` | SSML dramatic pause | Inline |

Lines starting with `%%` are stripped by `extract_clean.py` and ignored by `narrate.py`. `<break>` tags are stripped from the clean text and consumed by the TTS engine.

#### Vocabulary quiz chapter

After the final chapter of the story, add a "Vocabulary Review" chapter that reinforces the most impactful words. The quiz uses `%% QUIZ:` directives to tag each question with metadata for video assembly.

**Structure:**

```
%% VOICE: stability=0.55 similarity=0.75 style=0.20 speed=0.90
%% NOTE: Vocabulary Review

[Introduction explaining the quiz format]

<break time="3.0s" />

%% QUIZ: word=caliginous image=2
[Context sentence reusing the word as it appeared in the story.]
<break time="1.0s" /> What does caliginous mean?

<break time="5.0s" />

[Memorable explanation — defines the word, then paints a new vivid
picture using it in a fresh context.]

<break time="3.0s" />
```

**Quiz design guidelines:**

- **Word selection:** Pick 15–20 words that benefit most from reinforcement — unusual, beautiful, or easily confused words. Skip words whose meaning is obvious from common roots.
- **`word=X`:** The vocabulary term being tested.
- **`image=N`:** The index of the scene image where the word originally appeared. Used by `generate_quiz_cards.py` to create overlay images with that scene as background.
- **5-second pause** between question and answer gives the listener time to recall.
- **3-second pause** between questions provides clear separation.
- **Memorable answers:** Don't just define — paint a new vivid picture using the word. The listener should associate the word with two images: the story context and the explanation image.
- The prose between `%% QUIZ:` directives is narrated normally — no special TTS handling needed.

**Config.json:** Each quiz question also needs an entry in `config.json["video"]["quiz"]` for video overlay generation:

```json
"quiz": [
  {
    "word": "caliginous",
    "image": 2,
    "question": "What does caliginous mean?",
    "definition": "Dark, misty, and murky"
  }
]
```

#### Deriving the clean text

```bash
uv run extract_clean.py stories/salon
```

Reads `stories/salon/salon.txt`, strips all `%%` lines and `<break>` tags, writes `stories/salon/clean.txt`. The clean text is used for vocabulary audit, podcast transcript embedding, and as a reading reference. It is a derived artifact — never edited directly.

#### Voice profiles

Each story part gets a distinct voice tuning via `%% VOICE:` directives. The four ElevenLabs parameters:

- **Stability** (0–1): Lower = wider emotional range, more expressive inflection. Mournful or dramatic sections get low stability.
- **Similarity boost** (0–1): Fidelity to the voice sample. Raise for emotional sections to prevent the voice from drifting.
- **Style** (0–1): Amplifies the voice's natural characteristics. Higher for dramatic content, lower for calm narration.
- **Speed** (0.7–1.2): Faster for action, slower for reflection.

Each part's mood — sensory warmth, intellectual energy, tragedy, urgency, reflection — should map to a specific combination of these parameters.

#### Dramatic pauses

Insert `<break>` SSML tags at key moments — before important dialogue, after revelations, at emotional peaks. Typical durations:

```
<break time="0.8s" />   — before whispered advice, before dialogue
<break time="1.0s" />   — after revelations, at emotional turns
<break time="1.5s" />   — after significant quotations
<break time="2.0s" />   — before final lines of a chapter
<break time="3.0s" />   — between major parts
```

#### Vocabulary integration rules
1. **Context must teach.** Every rare word appears in a sentence where its meaning is inferable.
2. **Density must not overwhelm.** No more than 3–4 rare words per paragraph.
3. **Cluster by theme.** Sensory vocabulary in descriptive passages, intellectual vocabulary in analytical scenes, emotional vocabulary in personal moments.
4. **Repeat sparingly.** A word used more than twice across the entire story loses its impact.
5. **Factual accuracy is non-negotiable.** Every factual claim must be verifiable from the reference document.

#### Structural guidelines
- **Protagonist:** For historical settings, typically a fictional observer who witnesses events without distorting them — this preserves accuracy while allowing sensory and emotional access. For fictional settings, the protagonist can and should be an active participant who shapes events, forms relationships, and drives the narrative forward. An engaged protagonist produces stronger emotional resonance and more natural opportunities for rare vocabulary.
- **Parts/chapters:** ~10 parts of 1,000–1,200 words each, each with a distinct emotional register.
- **Arc:** Each story needs a trajectory — not just chronology but emotional and thematic development.

---

### Phase 4 — Multi-Perspective Review

**Agent roles:** 6 independent reviewer agents, each with a distinct persona
**Input:** The annotated draft from Phase 3 (clean text version)
**Output:** Structured feedback from each reviewer

Launch reviewers in parallel. Each reads the full story and produces feedback from their specific perspective:

#### 1. The Language Learner (B2/C1 English)
- Can I understand each rare word from context alone?
- Where am I lost? Where does the vocabulary density overwhelm?
- Which words need more contextual scaffolding?

#### 2. The Literary Critic
- Is this genuinely good writing or competent pastiche?
- Where are the clichés, the dead passages, the lazy transitions?
- Does the emotional arc earn its conclusion?
- Are there passages where vocabulary showing-off undermines the prose?

#### 3. The Domain Expert (historian, scientist, etc. — matching the story's subject)
- Are the facts accurate? Dates, names, events, material culture?
- Does anything feel anachronistic or misattributed?
- Would a specialist find this credible or cringeworthy?

#### 4. The Impatient Listener (hostile skeptic, easily bored)
- Where do I tune out? What's too slow, too dense, too self-indulgent?
- Which passages feel like filler?
- Is the opening hook strong enough? Does the first minute grab me?
- Where would I reach for the skip button?

#### 5. The Audio Production Ear
- Read this aloud mentally. Where does the prose stumble?
- Are there tongue-twisters, awkward consonant clusters, ambiguous pronunciations?
- Do the voice settings match the emotional tone of each chapter?
- Are the dramatic pauses placed at genuine emotional beats, not arbitrary intervals?

#### 6. The Vocabulary Optimizer
- Run against `vocabulary.md` — which high-value words are missing?
- Where could a rare word replace an ordinary one without straining?
- Are any words used more than twice? Which repetitions should be cut?
- Is the quiz chapter selecting the right 15–20 words for reinforcement?

Each reviewer produces:
- **3–5 critical issues** (must fix — factual errors, incomprehensible passages, broken emotional arc)
- **5–10 improvement opportunities** (should fix — weak passages, missed vocabulary, pacing)
- **Specific line-level notes** (could fix — word choices, awkward phrases, missing pauses)

---

### Phase 5 — Revision Rounds

**Agent role:** Revision Editor
**Input:** The Phase 3 draft + distilled feedback from all Phase 4 reviewers
**Output:** Revised `stories/{story}/{story}.txt`

The editor synthesizes all reviewer feedback, prioritizes by severity, and revises.

**Priority order:**
1. Factual errors (non-negotiable)
2. Incomprehensible vocabulary (context doesn't teach the word)
3. Narrative weaknesses (dead passages, broken arc, unconvincing emotion)
4. Audio issues (tongue-twisters, bad pause placement, voice setting mismatches)
5. Vocabulary gaps (missing high-value words, excessive repetition)
6. Stylistic polish (word choice refinements, rhythm)

**Iteration:** After revision, re-run a targeted subset of reviewers (typically the Language Learner and the Impatient Listener) on changed passages to verify fixes didn't introduce new problems. Two rounds is typical; three if major structural changes were needed.

**Exit criteria:**
- No critical issues from any reviewer
- Vocabulary audit shows ≥ target coverage
- All voice settings match chapter emotional tone
- The editor would personally listen to this for an hour

---

### Output
`stories/{story}/{story}.txt` — the annotated story (single source of truth).
`stories/{story}/outline.md` — dramatic outline (intermediate artifact, retained for reference).


## 6. Step 3 — Vocabulary Audit

### Goal
Measure coverage: how many of the target words actually appear in the story (across all stories produced so far)?

### Script
`audit_vocab.py` — no external dependencies.

**What it does:**
1. Runs `extract_clean.py` on each story to ensure clean texts are current
2. Parses `vocabulary.md` to extract all words with their categories
3. Generates inflected forms for each word (plurals, past tense, gerunds, adverbs)
4. Counts occurrences in each story's `clean.txt`
5. Outputs `vocab_audit.md` with overall and per-category coverage

```bash
uv run audit_vocab.py
```

### Feedback loop
After auditing, revise the story to incorporate unused words from under-represented categories — but only where they fit naturally. Force-fitting a word is worse than omitting it. The audit identifies opportunities; the writer decides whether to take them.


## 7. Step 4 — Text-to-Speech Synthesis

### Goal
Convert the annotated story into a professional-quality audiobook with embedded chapter markers **and** character-level timestamps for subtitle generation.

### Script
`narrate.py` — a single general script for all stories.

**Dependencies:** `elevenlabs`, `httpx`

```bash
# 1. Dry run — see chunk plan and quota check
uv run narrate.py stories/salon

# 2. Generate (after confirming ElevenLabs credit spend)
uv run narrate.py stories/salon --confirm
```

### Configuration
| Parameter | Value |
|-----------|-------|
| Model | `eleven_v3` (earlier episodes used `eleven_multilingual_v2`) |
| Output format | MP3, 44.1 kHz, 128 kbps |
| Max chunk size | 4,500 characters |
| Prosody context | 500 characters before/after each chunk |

### How it reads the annotated source

The script parses `stories/{story}/{story}.txt` directly:

1. `%% VOICE:` lines set voice parameters for the chunks that follow
2. `%% NOTE:` lines define chapter boundaries and labels
3. `<break>` tags are preserved in the text sent to ElevenLabs (the TTS engine handles them natively)
4. All other `%%` lines are ignored

No separate "narration preparation" step is needed — the story file already contains everything.

### Language and expression

`eleven_v3` auto-detects the language from the input text — no markup or language tags required. Foreign words embedded in English prose (e.g., French names, Latin phrases) are pronounced correctly without annotation.

Expressive audio tags can be inserted inline to control delivery:

```
He paused, then [whispers]said it so quietly she almost missed it.[/whispers]
The crowd erupted. [applause]
```

Available tags include `[laughs]`, `[whispers]`, `[sarcastic]`, `[sighs]`, `[excited]`, and sound effects like `[applause]`, `[gasps]`. These are optional — the model infers emotion from context and punctuation by default.

### Chunk strategy
The model supports up to 10,000 characters per call, but 4,500 is more reliable. Text is split at paragraph boundaries (double newlines) to preserve sentence-level prosody.

**Cross-chunk continuity:** Each API call sends 500 characters of surrounding text as `previous_text` and `next_text`. This maintains smooth intonation across chunk boundaries.

### TTS with timestamps

Use the ElevenLabs **with-timestamps** endpoint:

```python
response = client.text_to_speech.convert_with_timestamps(
    voice_id=VOICE_ID,
    text=chunk.text,
    model_id=MODEL_ID,
    output_format=OUTPUT_FORMAT,
    voice_settings=chunk.voice.api_voice_settings(),
    previous_text=prev_text,
    next_text=next_text,
)
```

**Response format:**
```python
{
    "audio_base64": "...",
    "alignment": {
        "characters": ["T", "h", "e", ...],
        "character_start_times_seconds": [0.0, 0.05, 0.11, ...],
        "character_end_times_seconds":   [0.05, 0.11, 0.18, ...]
    }
}
```

Each chunk produces two files in `narration/chunks/`:
- `chunk_NNN.mp3` — audio (decoded from `audio_base64`)
- `chunk_NNN.json` — character-level timestamps

**Important:** Chunk timestamps are **chunk-local** (start at 0.0). After concatenation, they must be offset by the cumulative duration of preceding chunks. The script handles this automatically.

### Processing steps

1. Parse the annotated story into chunks with voice settings
2. Check ElevenLabs quota (character credits remaining)
3. Display cost estimate and require `--confirm`
4. Generate each chunk via `convert_with_timestamps` (resumable — skips existing files)
5. Save audio + timestamps to `narration/chunks/`
6. Read durations via `ffprobe`
7. Group chunks into chapters by `%% NOTE` labels
8. Concatenate via `ffmpeg` concat demuxer (lossless)
9. Embed chapter markers via ffmetadata → `narration/narration.m4b`
10. Generate SRT subtitles from alignment data → `narration/subtitles.srt`

Step 10 converts per-chunk character timestamps into word-level timestamps, applies cumulative duration offsets, groups words into subtitle cues, and writes the SRT file.

### Output

All output goes to `stories/{story}/narration/`:

| File | Description |
|------|-------------|
| `chunks/chunk_NNN.mp3` | Individual audio chunks |
| `chunks/chunk_NNN.json` | Character-level timestamps per chunk |
| `narration.mp3` | Concatenated audio |
| `narration.m4b` | Audiobook with chapters |
| `subtitles.srt` | SRT subtitles |

### ElevenLabs reference
`elevenlabs_reference.md` documents the full API: voice settings, SSML support, model comparison, prosody continuity techniques, audiobook production workflow, and common artifacts.


## 8. Step 5 — Visual Reference Collection

### Goal
Assemble a library of period-authentic paintings, photographs, or other visual sources to use as style and character anchors for AI image generation.

### Process

1. **Research visual sources.** For each historical figure: identify the most useful contemporary portrait(s). For each key scene or setting: find paintings, engravings, or photographs that capture the right atmosphere.
2. **Document sources.** Record artist, date, medium, museum, and source URL for each reference. Note physical description details useful for prompts.
3. **Download.** Save to `stories/{story}/references/` with descriptive filenames.

### Research documents

Store in the story directory:
- `visual_references.md` — per-figure and per-scene portrait/painting guide with source URLs and physical descriptions
- `visual_references_settings.md` — detailed research on interiors, architecture, furniture, lighting, costume, and atmosphere

### Script
`download_references.py`

**Dependencies:** `httpx`

```bash
uv run download_references.py stories/salon
```

**What it does:**
1. Takes a list of source URLs (e.g., Wikimedia Commons pages)
2. Downloads each image to `stories/{story}/references/`
3. Resumable: skips existing files

### Reference categories

A typical collection includes:

- **Portraits** — one or more per named character. These become the basis for character sheets in Step 6.
- **Scene references** — paintings depicting key settings. Choose 1–2 as **primary style anchors** that define the overall visual language.
- **Setting and atmosphere** — architecture, landscapes, objects, material culture.


## 9. Step 6 — Character Sheet Generation

### Goal
Generate multi-angle character reference sheets for every named character, establishing a consistent visual identity used across all illustrations.

### Why character sheets?
Without them, the same character may look different in every scene. A character sheet locks in the visual identity so that the image model can reproduce it consistently across different scenes, poses, and lighting conditions.

### Source material

**Historical characters:** Use the reference portraits collected in Step 5 as the primary anchor. The sheet expands a single portrait into multiple angles and poses while staying faithful to the known likeness. Include the original reference painting in every generation call.

**Fictional characters:** Design deliberately before generating. For each character, write a detailed visual brief in `reference.md` specifying: age, build, coloring, face shape, distinctive features, and signature styling. Clothing communicates character: an archivist in a worn cardigan tells a different story than one in a crisp blazer. Make every choice deliberate. Generate from the description; the first successful generation establishes the canonical look.

### What each sheet contains

A single composite image showing the character from multiple angles, establishing their canonical appearance for all subsequent illustrations:

1. **Face — front view** — neutral expression, clear even lighting, head and shoulders
2. **Face — three-quarter view** — the angle most commonly used in scene illustrations
3. **Full body** — standing pose showing build, posture, proportions, and signature outfit
4. **Styling sample** — the character's signature wardrobe, accessories, and grooming as a deliberate design statement. Clothing, accessories, and grooming are character-building choices, not afterthoughts.

All views must maintain consistent physical features, coloring, and costume across angles. The sheet is the single visual source of truth for what this person looks like — every subsequent illustration references it.

### Script
`generate_character_sheets.py`

**Dependencies:** `google-genai`, `Pillow`

```bash
uv run generate_character_sheets.py stories/salon          # dry run
uv run generate_character_sheets.py stories/salon --test    # one character
uv run generate_character_sheets.py stories/salon --confirm # all
```

### Configuration
| Parameter | Value |
|-----------|-------|
| Model | `gemini-3-pro-image-preview` |
| API auth | `GOOGLE_API_KEY` environment variable |

### Prompt structure

Each call includes:
1. **Style prefix** — the same universal style prefix used for illustrations
2. **Character description** — name, age, physical traits, costume, role
3. **View specification** — which angles/poses to include
4. **Reference images** — the historical portrait (if available) labeled as "CHARACTER REFERENCE — the subject must closely resemble this portrait"

### Character list

Build a table for each story mapping characters to their type (historical/fictional), reference portrait(s), and key scenes they appear in. This determines how many sheets to generate and which references to include.

### Using character sheets in illustration generation

In Step 7, every scene prompt that features a named character must include that character's sheet as a reference image, labeled:
> "CHARACTER SHEET — [Name] must match this reference exactly: same face, build, costume, and colouring."

The sheet gives the model multiple angles to work from, producing much more consistent likenesses than single-portrait references.

### Output
`stories/{story}/character_sheets/*.png` — one reference sheet per named character.


## 10. Step 7 — Illustration Generation

### Goal
Generate one illustration per narrative scene — period-authentic, in a consistent visual style, optimized for Ken Burns animation and Veo 3 compatibility.

### Script
`generate_visuals.py`

**Dependencies:** `google-genai`, `Pillow`

```bash
uv run generate_visuals.py stories/salon              # dry run
uv run generate_visuals.py stories/salon --test        # first image only
uv run generate_visuals.py stories/salon --confirm     # all
```

### Configuration
| Parameter | Value |
|-----------|-------|
| Model | `gemini-3-pro-image-preview` (Gemini 3 Pro) |
| Resolution | 1376 × 768 px (16:9) |
| API auth | `GOOGLE_API_KEY` environment variable |
| Rate limit | 1 second between calls + retry on 429 |

### Style architecture

**Universal style prefix** — prepended to every prompt. This enforces visual consistency across all illustrations. The prefix should specify:

- Art style and reference artists (e.g., luminist, Impressionist, documentary)
- Colour palette and lighting approach
- Level of detail and realism
- Aspect ratio and composition guidelines
- Technical constraints for animation compatibility

**Key constraints for Veo 3 compatibility:**
- "No canvas texture, no craquelure, no grain" — Veo 3 interprets texture artifacts as motion targets, creating jittery animations
- "Clean edges between subjects" — motion clarity when animated
- Atmospheric lighting styles (e.g., luminist golden haze) allow natural light shifts in animation
- 16:9 cinematic widescreen — YouTube native format

**Style anchors** — 1–2 reference paintings included in every API call, selected from `references/`. They define the overall visual language. Every illustration inherits their DNA.

**Per-scene character sheets** — up to 4 additional reference images per call from `character_sheets/`. The API receives them as labeled image inputs:
- "STYLE REFERENCE — use this lighting and atmosphere"
- "CHARACTER SHEET — [Name] must match this reference exactly"

### Image plan

Define an `ImageSpec` for each scene: index, filename, approximate timestamp, chapter, scene prompt, and reference shortnames. Aim for ~3 images per chapter, ~30 total for a 10-chapter story.

### Output
`stories/{story}/visuals/NN_scene_name.png`

Resumable: skips existing PNG files > 1 KB. Delete a file to regenerate.


## 11. Step 8 — Animation

### Goal
Animate key scenes using Veo 3 image-to-video generation. Animations punctuate the video — the "painting comes alive" effect — while most images remain as Ken Burns stills.

### Script
`generate_animations.py`

**Dependencies:** `google-genai`, `Pillow`, `httpx`

```bash
uv run generate_animations.py stories/salon              # dry run
uv run generate_animations.py stories/salon --test        # first scene
uv run generate_animations.py stories/salon --confirm     # all
```

### Configuration
| Parameter | Value |
|-----------|-------|
| Model | `veo-3.0-generate-001` (Google Veo 3) |
| Duration | 8 seconds per clip |
| Aspect ratio | 16:9 |
| Person generation | `allow_adult` |
| Poll interval | 15 seconds |
| Max poll time | 600 seconds (10 minutes) |

### Tier system

Not all scenes benefit equally from animation. Rank by narrative impact:

**Tier 1 — Structural (must animate):** Opening, climax, and closing.

**Tier 2 — Emotional beats (high impact):** Scenes where motion deepens the feeling.

**Tier 3 — Atmospheric (nice to have):** Scenes where subtle motion adds immersion.

Aim for 8–10 animations total. Budget Tier 1 first, then Tier 2, then Tier 3.

### Motion prompt design

Each `AnimSpec` includes a motion prompt that describes **only the motion**, not the scene content (the source image provides that). Principles:

- **Camera motion:** Slow and deliberate. Slow push-ins, no handheld shake.
- **Subject motion:** Subtle and atmospheric — flicker, drift, sway. Not action.
- **Loopable clips:** Start and end in similar states so they can repeat seamlessly.

Review each animation before including it. Exclude animations with unnatural motion and fall back to Ken Burns for those scenes.

### Output
`stories/{story}/visuals/NN_scene_name.mp4` — alongside the source PNG.


## 11.5. Step 7.5 — Quiz Card Generation

### Goal
Generate quiz overlay images — question cards and answer cards — for the vocabulary review chapter. Each card composites text over a darkened version of the scene image where the word originally appeared.

### Script
`generate_quiz_cards.py`

**Dependencies:** `Pillow`

```bash
uv run generate_quiz_cards.py stories/salon              # dry-run
uv run generate_quiz_cards.py stories/salon --confirm     # generate all
```

### Input
- `config.json["video"]["quiz"]` — word, image index, question text, short definition
- `visuals/manifest.json` — maps image indices to filenames
- `visuals/*.png` — scene illustrations (used as card backgrounds)

### Cover card

A **cover card** (`visuals/quiz/cover.png`) displays during the quiz intro narration (~20 seconds of "Now let us revisit some of the remarkable words...") before the first vocabulary word begins. Without it, the first question card appears immediately when the chapter starts, causing every card to display ~20 seconds too early.

- Background: title card image (index 0) with heavy dark overlay
- Title: "Vocabulary Review" in large gold text
- Bullet points in white describing the quiz format
- Subtitle: word count in italic grey
- Generated automatically alongside Q&A cards (skipped if already exists)

### For each quiz question, generates two images:

1. **Question card** (`visuals/quiz/q_NN_word.png`):
   - Background: the referenced scene image, darkened with semi-transparent overlay
   - Top: the vocabulary word in large gold/amber serif text
   - Center: the question text in white
   - Bottom: "Take a moment to think..." in smaller italic grey

2. **Answer card** (`visuals/quiz/a_NN_word.png`):
   - Background: same scene image with a lighter overlay
   - Top: the vocabulary word in large gold/amber serif text
   - Center: the short definition in white

### Image specs
| Parameter | Value |
|-----------|-------|
| Resolution | 1376 × 768 (16:9, matches illustrations) |
| Word text | 72pt bold serif, gold (218, 175, 72) |
| Body text | 38–42pt regular serif, white |
| Question overlay | RGBA (0, 0, 0, 180) — heavy darken |
| Answer overlay | RGBA (0, 0, 0, 140) — moderate darken |
| Font | System serif (Times New Roman, Georgia, DejaVu Serif) |

### Output
`stories/{story}/visuals/quiz/` — question and answer card PNGs. Resumable: skips existing files > 1 KB.


## 12. Step 9 — Video Assembly

### Goal
Synthesize all illustrations + animations + narration into a single video with Ken Burns effects, animation crossfades, and chapter markers.

### Script
`assemble_video.py`

**Dependencies:** None (uses ffmpeg/ffprobe via subprocess)

```bash
uv run assemble_video.py stories/salon              # dry run
uv run assemble_video.py stories/salon --confirm     # build
```

### Configuration
| Parameter | Value |
|-----------|-------|
| Resolution | 1280 × 720 (720p) |
| Codec | H.264 libx264, CRF 18 |
| Preset | fast |
| FPS | 24 |
| Fade duration | 1.5 seconds (still ↔ animation) |

### Timeline structure

Image timing is driven by audio timestamps, not equal division. Two sources provide the timestamps:

**Story chapters (manifest timestamps):** Each entry in `visuals/manifest.json` has a `"timestamp": "MM:SS"` field indicating when that scene begins in the narration. The first image of each chapter starts at the chapter boundary (from M4B chapter markers); subsequent images start at their manifest timestamp; the last image extends to the chapter end. This produces variable durations per image that match the actual narration.

**Quiz chapter (SRT timestamps):** The vocabulary review chapter uses timestamps extracted from `narration/subtitles.srt`. For each quiz word, the script finds the first subtitle cue containing that word after the chapter start. The cover card (auto-detected from `visuals/quiz/cover.png`) absorbs the intro narration. Each question card starts when its word appears in the audio; each answer card starts at the midpoint between its word and the next. Quiz cards use gentle Ken Burns motion (5% zoom) to keep text readable. No animations are used in the quiz chapter.

**Fallback:** If a chapter has fewer than two timestamped images, equal division is used.

### Ken Burns effects

Four presets cycle for visual variety:
1. **zoom_in** — slow push toward center
2. **pan_right** — slow drift rightward
3. **zoom_out** — slow pull back
4. **pan_left** — slow drift leftward

Source images are upscaled to **5120px** before the zoompan filter, then cropped/panned at 1280×720. The 15% zoom range provides gentle motion without disorientation.

**Quiz card presets:** Quiz cards contain text that must remain legible, so they use a reduced set of presets (`zoom_in`, `zoom_out` only) with a gentler 5% zoom range instead of 15%. No panning — only centered zoom to keep text readable throughout.

**Why 5120px:** At 2560px source with 24fps over long segments, pixel travel is only ~0.4 px/frame — causing visible stepping/stutter. At 5120px, pixel travel is ~1.2 px/frame, well above the threshold for smooth subpixel motion. The centering formula uses ffmpeg's `ow`/`oh` output variables: `(iw-ow/zoom)/2` — not `iw/2-(iw/zoom/2)`, which only centers correctly when input width equals output width.

### Animation blending ("painting comes alive")

For animated segments:
1. Ken Burns still plays
2. **Crossfade in** (1.5s) to animation
3. Animation plays (8s)
4. **Crossfade out** (1.5s) back to still
5. Ken Burns still resumes

**Insertion timing:**
- **Non-loopable animations:** Inserted once, at 40% of segment duration
- **Loopable animations:** Inserted every ~35–40 seconds with 30-second spacing

Implemented by building sub-clips and joining them with ffmpeg's `xfade` filter.

### Assembly steps

1. Read chapter markers from M4B via `ffprobe`
2. Calculate timeline: which image plays when, for how long
3. Build each segment (Ken Burns, or Ken Burns + animation blend)
4. Concatenate all segments via concat demuxer
5. Write chapter metadata (ffmetadata format)
6. Mux: video stream + audio stream + chapter markers

### Output
`stories/{story}/visuals/final.mp4`

Intermediate segments are preserved in `visuals/segments/` for incremental rebuilds.


## 13. Step 10 — Thumbnail & YouTube Metadata

### Thumbnail

`generate_thumbnail.py` — uses the same Gemini API and style anchors as the illustrations.

```bash
uv run generate_thumbnail.py stories/salon
```

The thumbnail prompt should describe a bold, centered composition readable at small sizes — featuring the story's most recognizable character or scene. Include the relevant character sheet for accuracy.

Output: `stories/{story}/visuals/thumbnail.png` (1376 × 768)

### YouTube metadata

Two documents in `stories/{story}/upload/`:

**`metadata.md`** — the comprehensive reference, not limited by YouTube's character count. Full production details, voice settings, style explanation, scene annotations, reference sources, and reading list.

**`upload.json`** — YouTube-formatted metadata, condensed to fit the ~5,000-character description limit:
```json
{
  "title": "...",
  "description": "...",
  "tags": [...],
  "categoryId": "27",
  "privacy": "public",
  "language": "en"
}
```

Chapter timestamps must appear as lines starting with `MM:SS` in the description for YouTube auto-detection. The first chapter must begin at `00:00`.


## 14. Step 11 — Upload & Publish

### Tool
`youtubeuploader` (CLI)

### Command

```bash
youtubeuploader \
  -secrets <path_to_client_secrets.json> \
  -filename stories/{story}/visuals/final.mp4 \
  -thumbnail stories/{story}/visuals/thumbnail.png \
  -caption stories/{story}/narration/subtitles.srt \
  -metaJSON stories/{story}/upload/upload.json \
  -metaJSONout stories/{story}/upload/result.json
```

- `-secrets` — Google OAuth client secrets. On first run, opens a browser for authentication and saves a `request.token` for subsequent uploads.
- `-caption` — SRT subtitle file, uploaded alongside the video. YouTube processes it immediately — no waiting for auto-sync or ASR.
- `-metaJSONout` — captures response metadata (video ID, URL, processing status).


## 15. Step 12 — Podcast Publication

### Goal
Package the audiobook as an **enhanced podcast** — an MP3 with embedded chapter markers, per-chapter artwork, full ID3 metadata, and an accompanying transcript.

### Script
`prepare_podcast.py`

**Dependencies:** `mutagen`, `Pillow`

```bash
uv run prepare_podcast.py stories/salon
```

### Why podcast?
The video is the primary format, but a podcast reaches a different audience: commuters, walkers, people who listen with the screen off. The enhanced podcast format provides chapter artwork for visual context without requiring video, and embedded chapters let listeners skip between story parts.

### ID3v2 metadata

The MP3 gets full ID3v2.4 tags embedded via `mutagen`:

| Tag | Field | Description |
|-----|-------|-------------|
| `TIT2` | Title | Episode title |
| `TPE1` | Artist | Creator name |
| `TALB` | Album | Show name |
| `TCON` | Genre | Podcast / Audiobook |
| `TDRC` | Year | Publication year |
| `TLAN` | Language | `eng` |
| `COMM` | Comment | Episode description |
| `APIC` | Cover art | Thumbnail resized to 3000×3000 |
| `USLT` | Lyrics/Transcript | Full story text (fallback for apps without timed transcript support) |

### Chapter markers with artwork

Each chapter is an ID3v2 **CHAP** frame containing:
- Start and end timestamps (milliseconds)
- Chapter title (as a `TIT2` sub-frame)
- Chapter artwork (as an `APIC` sub-frame) — the corresponding illustration

A **CTOC** (Table of Contents) frame lists all chapters in order, enabling chapter-skip navigation.

```python
from mutagen.id3 import ID3, CHAP, CTOC, TIT2, APIC, CTOCElement

tag.add(CHAP(
    element_id="chap0",
    start_time=0,
    end_time=5600,
    sub_frames=[
        TIT2(encoding=3, text=["Chapter Title"]),
        APIC(encoding=3, mime="image/jpeg", type=3,
             desc="Chapter 0", data=artwork_bytes),
    ],
))

tag.add(CTOC(
    element_id="toc",
    flags=CTOCElement.TOP_LEVEL | CTOCElement.ORDERED,
    child_element_ids=["chap0", "chap1", ...],
    sub_frames=[TIT2(encoding=3, text=["Table of Contents"])],
))
```

### Chapter artwork preparation

Illustrations are 1376×768 (16:9). Podcast chapter art must be **square** (1:1). For each illustration:

1. **Center-crop** to 768×768 (takes the central square)
2. **Upscale** to 3000×3000 via Lanczos (Apple Podcasts recommended max)
3. **Encode** as JPEG at quality 85

For images with important off-center content, a manual crop offset can be specified in the image manifest.

### Podcasting 2.0 chapters (JSON)

For apps that support the [Podcasting 2.0 namespace](https://github.com/Podcastindex-org/podcast-namespace/blob/main/chapters/jsonChapters.md), generate an external `chapters.json`:

```json
{
  "version": "1.2.0",
  "title": "Episode Title",
  "author": "Author Name",
  "chapters": [
    { "startTime": 0, "title": "Chapter 1", "img": "https://..." },
    { "startTime": 120.5, "title": "Chapter 2", "img": "https://..." }
  ]
}
```

The JSON chapters can have per-scene granularity (all illustrations), while ID3 CHAP frames may use coarser chapter boundaries (story parts) to avoid overwhelming chapter-skip UIs.

### Transcript in the RSS feed

The SRT subtitles serve double duty via the Podcasting 2.0 transcript tag:

```xml
<podcast:transcript url="https://example.com/podcast/transcript.srt"
                    type="application/srt" />
```

Supported formats: SRT, VTT, JSON (Podcasting 2.0), plain text.

### Platform chapter support

| Platform | ID3 CHAP | Chapter artwork | Podcasting 2.0 JSON | Transcript |
|----------|----------|-----------------|----------------------|------------|
| Apple Podcasts | Yes | Yes | No (uses ID3) | Yes (auto + provided) |
| Spotify | Yes | No | No | Yes (auto) |
| Overcast | Yes | Yes | Yes | Yes |
| Pocket Casts | Yes | Yes | Yes | Yes |
| Castro | Yes | Yes | No | No |
| Podverse / Fountain | Yes | Yes | Yes | Yes |

Provide both ID3 CHAP and Podcasting 2.0 JSON for maximum compatibility.

### Processing steps

1. Copy `narration/narration.mp3` as the base
2. Center-crop and upscale each illustration to 3000×3000 JPEG → `podcast/art/`
3. Center-crop and upscale thumbnail to 3000×3000 for cover art
4. Embed ID3v2.4 global metadata
5. Embed CHAP frames with chapter artwork
6. Embed CTOC frame for chapter navigation
7. Generate `chapters.json` (Podcasting 2.0, per-scene granularity)
8. Generate `feed.xml` (RSS 2.0 + iTunes + Podcasting 2.0 namespaces)
9. Convert `narration/subtitles.srt` to WebVTT → `podcast/subtitles.vtt`
10. Generate `chapter_entry_guide.txt` — copy-paste chapter data for hosting dashboard
11. Generate `descriptions.txt` — show-level and episode descriptions (includes YouTube link from `upload/result.json` if available)

### Output

All output goes to `stories/{story}/podcast/`:

| File | Description |
|------|-------------|
| `podcast.mp3` | Enhanced MP3 with chapters, artwork, metadata, transcript |
| `chapters.json` | Podcasting 2.0 chapter file |
| `feed.xml` | RSS feed template |
| `subtitles.vtt` | WebVTT transcript (converted from SRT) |
| `chapter_entry_guide.txt` | Copy-paste chapter data for hosting dashboard |
| `descriptions.txt` | Show and episode descriptions |
| `art/*.jpg` | Square chapter artworks + cover (3000×3000) |


## 16. Tools & Services Summary

| Tool | Role | Key Settings |
|------|------|--------------|
| **Claude Code** | Orchestrator, writer, prompt engineer | — |
| **ElevenLabs** | Text-to-speech + timestamps + SRT | `eleven_v3` (default); per-chapter stability/style/speed; `convert_with_timestamps` |
| **Google Gemini** | Illustration + character sheet generation | `gemini-3-pro-image-preview`; 1376×768, 16:9, style anchors |
| **Google Veo 3** | Image-to-video animation | `veo-3.0-generate-001`; 8s clips, 16:9 |
| **Pillow** | Quiz card generation, image processing | 1376×768 overlays, serif text, RGBA compositing |
| **ffmpeg** | Audio/video assembly | libx264 CRF 18, 24fps; zoompan, xfade, concat, chapters |
| **youtubeuploader** | YouTube publishing | metaJSON, thumbnail, caption |
| **mutagen** | MP3 ID3 tag embedding | ID3v2.4 CHAP, CTOC, APIC, USLT |
| **uv** | Python script runner | PEP 723 inline deps |


## 17. Design Principles

### Single source of truth
The annotated story file (`{story}.txt`) is the only file that is manually edited. Everything else — clean text, audio, subtitles, metadata — is derived from it. This eliminates drift between the "clean" and "narrated" versions.

### Per-story isolation
Each story is a self-contained directory under `stories/`. Scripts are general and take a story path. No story-specific scripts, no story-specific filenames. A new story is just a new directory.

### Resumability
Every script checks for existing outputs before regenerating. Partial failures don't restart from scratch. This matters because API calls cost money and time.

### Dry-run first
Every generation script supports a preview mode (no `--confirm`). It shows the full plan: what exists, what's pending, estimated cost. The user approves before any API calls are made.

### Test-then-batch
Image and animation scripts support `--test` mode: generate one item, review it, then proceed to batch generation. This catches style problems before wasting many API calls.

### Idempotency
Running any script twice produces the same result. Existing files are never overwritten unless explicitly deleted first.

### Separation of concerns
- **Annotated story** — prose + voice directives + pauses. The creative artifact.
- **Clean text** — derived, no markup. For audit, transcript, reading.
- **Scripts** — general tools that operate on any story directory.
- **Generated assets** — live in standardized subdirectories within each story.

### PEP 723 inline dependencies
Every script declares its dependencies inline:
```python
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow"]
# ///
```
Run with `uv run script.py` — no virtual environment setup, no requirements.txt, no pip install.

### Quality over quantity
- One carefully composed image per scene is better than three generic ones.
- One emotional animation is better than ten mechanical ones.
- One natural vocabulary encounter is better than three forced ones.

### Character consistency via reference sheets
Never rely on text prompts alone for character appearance. Generate character sheets once (Step 6), then include them in every illustration call. This is the single most effective technique for visual consistency across a long narrative.

### The vocabulary teaches itself
No definitions appear in the text. No footnotes. No glossary. The prose is written so that context makes meaning clear. Vocabulary acquired through reading is retained longer and understood more deeply than vocabulary memorized from lists.
