# HMSP — Hippopotomonstrosesquippedaliophobia

<p align="center">
  <img src="podcast/cover_hmsp.jpg" alt="HMSP Podcast Cover" width="300">
</p>

An AI-agent production pipeline for audiobook videos and podcasts that teach rare English vocabulary through fiction.

Each episode is set in a different world — historical, philosophical, scientific — where words like *tenebrous*, *chicanery*, and *crepuscular* appear as the natural language of the story. Listeners absorb vocabulary from context, the way they would from a novel — no definitions, no flashcards.

**Listen:** [Apple Podcasts](https://podcasts.apple.com/us/podcast/hmsp-hippopotomonstrosesquippedaliophobia/id1877018668) | [Spotify](https://open.spotify.com/show/0gQTzy958UUthuHlZX8Hep) | [RSS](https://rss.com/podcasts/hmsp)
**Watch:** [YouTube](https://www.youtube.com/@DominikOtto) (illustrated visuals + time-synced subtitles)

## How it works

A human directs; AI agents execute. The pipeline turns a vocabulary list and a setting into a fully produced audiobook video and enhanced podcast — narrated, illustrated, animated, subtitled, and published.

```
vocabulary.md (master word list)
      |
      v
Research ---------> reference.md
      |
      v
Writing (5-phase) -> {story}.txt (annotated source of truth)
      |
      v
TTS Synthesis -----> narration.m4b + subtitles.srt
      |
      v
Character Sheets --> character_sheets/*.png
      |
      v
Illustrations -----> visuals/*.png
      |
      v
Animations --------> visuals/*.mp4
      |
      v
Quiz Cards --------> visuals/quiz/*.png
      |
      v
Video Assembly ----> {story}_final.mp4
      |
      v
Upload + Podcast --> YouTube, Apple Podcasts, Spotify
```

Every script takes a story directory as its first argument:

```bash
uv run narrate.py stories/{story}
uv run generate_visuals.py stories/{story} --confirm
uv run assemble_video.py stories/{story} --confirm
uv run prepare_podcast.py stories/{story}
```

## AI tools

### [Claude Code](https://claude.ai/claude-code) (Anthropic) — Orchestrator & writer

The creative partner and production orchestrator. In conversational collaboration with the human director, it:

- Writes original fiction embedding rare vocabulary in natural narrative context
- Designs characters with detailed visual briefs
- Engineers all image and animation prompts
- Writes every Python script in the pipeline
- Generates YouTube metadata, podcast descriptions, and RSS feeds

### [ElevenLabs](https://elevenlabs.io/) — Narration

Model [`eleven_multilingual_v2`](https://elevenlabs.io/docs/guides/text-to-speech/models#eleven-multilingual-v2). Text is split into overlapping chunks with prosody context (`previous_text`/`next_text`) for seamless cross-chunk intonation. Character-level alignment timestamps drive SRT subtitle generation. Voice parameters (stability, similarity, style, speed) are tuned per chapter to match the narrative mood. Output includes M4B with chapter markers.

### [Google Gemini](https://ai.google.dev/) — Illustrations & character sheets

Model [`gemini-3-pro-image-preview`](https://ai.google.dev/gemini-api/docs/image-generation) generates photorealistic 1376x768 scenes. Every API call includes:

- A universal style prefix (cinematic lighting, period-accurate detail)
- Two architectural style-anchor photographs for tonal consistency
- Relevant character reference sheets for visual continuity across scenes

Character sheets establish a canonical look (front face, three-quarter, full body) that anchors every subsequent illustration.

### [Google Veo 3](https://deepmind.google/models/veo/) — Animation

Model [`veo-3.0-generate-001`](https://ai.google.dev/gemini-api/docs/video) produces 8-second image-to-video clips from key illustrations. Scenes are tiered by narrative impact: critical (opening, climax, ending), high-impact (revelations, confrontations), and atmospheric (establishing shots). Animations are blended into Ken Burns stills via crossfade transitions.

### [FFmpeg](https://ffmpeg.org/) — Audio & video assembly

Ken Burns pan/zoom on all images (source upscaled to 5120px, four cycling presets). Animations blended into stills with crossfade transitions. Image timing is driven by audio timestamps from the narration — manifest timestamps for story scenes, SRT subtitle timestamps for quiz cards. H.264 CRF 18, 720p at 24 fps.

### [Mutagen](https://mutagen.readthedocs.io/) — Podcast metadata

Embeds ID3v2.4 tags into the podcast MP3: chapter markers (CHAP frames) with per-chapter artwork, table of contents (CTOC), cover art, and full transcript. Generates [Podcasting 2.0](https://github.com/Podcastindex-org/podcast-namespace) `chapters.json` and RSS feed with iTunes and Podcasting 2.0 namespaces.

### [Pillow](https://pillow.readthedocs.io/) — Image processing

Quiz card generation (text overlays on darkened scene backgrounds), artwork cropping and resizing for podcast chapters, and thumbnail compositing.

## Project structure

```
stories/{story}/
  {story}.txt              # Annotated source (single source of truth)
  clean.txt                # Derived clean text (no annotations)
  config.json              # Voice, chapter structure, quiz, animations, podcast
  reference.md             # Research document
  visuals.json             # Image generation prompts and style config
  animations.json          # Animation prompts and tiering
  narration/
    narration.m4b          # Audiobook with chapter markers
    subtitles.srt          # Word-level subtitles from alignment
  visuals/
    manifest.json          # Image index with timestamps
    *.png                  # Illustrations
    *.mp4                  # Animations
    quiz/                  # Vocabulary review cards
  upload/
    upload.json            # YouTube metadata
  podcast/
    podcast.mp3            # Enhanced MP3 with chapters + artwork
    chapters.json          # Podcasting 2.0 chapters
    subtitles.vtt          # WebVTT transcript
    feed.xml               # RSS feed template
```

## Scripts

| Script | Purpose |
|--------|---------|
| `narrate.py` | ElevenLabs TTS with chapter markers and subtitle generation |
| `generate_character_sheets.py` | Multi-angle character reference sheets via Gemini |
| `generate_visuals.py` | Scene illustrations via Gemini with style anchors |
| `generate_animations.py` | Image-to-video via Veo 3 |
| `generate_quiz_cards.py` | Vocabulary review cards (Pillow text overlay) |
| `generate_thumbnail.py` | YouTube thumbnail via Gemini |
| `assemble_video.py` | FFmpeg video assembly with Ken Burns + animation blending |
| `prepare_podcast.py` | Podcast MP3 with ID3 chapters, artwork, VTT, RSS |
| `extract_clean.py` | Strip annotations from source text |
| `audit_vocab.py` | Measure vocabulary coverage across stories |
| `download_references.py` | Fetch visual reference images |
| `get_youtube_token.py` | OAuth2 token for YouTube uploads |
| `upload_captions.py` | Upload SRT subtitles to YouTube |

## Runtime

All scripts use [PEP 723](https://peps.python.org/pep-0723/) inline metadata and run via [`uv`](https://docs.astral.sh/uv/) — no virtual environment management needed. Dependencies are declared per-script and resolved automatically:

```python
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
```

External tools: [`ffmpeg`](https://ffmpeg.org/), [`ffprobe`](https://ffmpeg.org/ffprobe.html), [`youtubeuploader`](https://github.com/porjo/youtubeuploader).

## Production recipe

See [PRODUCTION_RECIPE.md](PRODUCTION_RECIPE.md) for the complete methodology — 1,200+ lines covering every step from topic selection to publication.