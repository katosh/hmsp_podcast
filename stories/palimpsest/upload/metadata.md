# YouTube Upload Metadata

## Title

The Palimpsest of Ashworth Hall | Rare Vocabulary in Context — An AI-Narrated Story of Academic Corruption


## Description

A thirty-minute immersive audiobook that teaches rare and sophisticated English vocabulary through vivid contemporary fiction. Follow Eleanor Vance, a young archivist, as she uncovers decades of institutional corruption hidden in the palimpsest pages of a university's founding documents — and discovers that her own grandmother was among those silenced.

Dozens of uncommon English words — tenebrous, palimpsest, chicanery, perspicacious, meretricious, sesquipedalian, stentorian, pusillanimous, toska, fugacious, stygian, crepuscular, casuistry, ignominy, mendacity, indefatigable, and many more — are woven into the prose so that their meaning becomes clear from narrative context alone. No definitions, no flashcards: just a compelling story that makes listening itself a natural act of vocabulary acquisition.

A vocabulary review quiz follows the story at 30:18 — test yourself on 18 key words.

Every element of this video — the writing, narration, 27 illustrations, 9 animated sequences, character sheets, thumbnail, and final video assembly — was produced through AI-assisted tooling, directed and curated by a human. This description documents the full production pipeline in detail.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PRODUCTION PIPELINE — AI TOOLS & SERVICES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

◆ WRITING & ORCHESTRATION

Tool: Claude Code (CLI) by Anthropic
Model: Claude Opus 4.6 (claude-opus-4-6)

Claude Code served as the creative partner and production orchestrator for the entire project. In conversational collaboration with a human director, it:
- Wrote the original story, embedding rare English vocabulary in natural narrative context
- Designed five original fictional characters with detailed visual briefs, inspired by but not copying real-world references (Eleanor Vance's design was inspired by the young Joan Didion — "her daughter, not a copy")
- Generated character reference sheets (multi-angle face + full body) for visual consistency across all illustrations
- Researched architectural references from Wikimedia Commons and designed the "Ashworth Palette" — warm amber/gold (truth, lamplight) vs cool slate-blue/grey (stone, corruption)
- Wrote all Python production scripts (narration, STT alignment, subtitle generation, image generation, animation, thumbnail, video assembly, podcast preparation)
- Engineered detailed image generation prompts, one per scene, with character sheets and architectural references for consistency
- Designed a tiered animation priority system (critical / high-impact / atmospheric) and wrote motion descriptions for each animated scene
- Wrote the vocabulary review quiz chapter and all metadata
- Planned the video assembly timeline: chapter-aligned image timing, Ken Burns preset cycling, animation insertion timing and crossfade blending

All scripts were executed via `uv run` with PEP 723 inline script dependencies.


◆ NARRATION — ElevenLabs Text-to-Speech

Service: ElevenLabs (elevenlabs.io)
Model: eleven_multilingual_v2
Voice ID: e5WNhrdI30aXpS2RSGm1
Output format: MP3, 44100 Hz, 128 kbps

The narration was generated in overlapping chunks with prosody context (previous_text / next_text) to maintain natural intonation across chunk boundaries. SSML-style <break> tags were used for dramatic pauses between chapters.

Voice parameters were tuned per chapter to match the narrative mood. The ElevenLabs API controls:
- stability (0.0–1.0): lower values allow wider emotional range
- similarity_boost (0.0–1.0): fidelity to the original voice sample
- style (0.0–1.0): amplifies expressive characteristics
- speed (0.7–1.2): playback rate

Chunks were concatenated with silence inserted at chapter boundaries, then muxed into the final M4B audiobook using ffmpeg with chapter markers for navigation.


◆ CHARACTER SHEETS — Google Gemini

Service: Google AI Studio / Gemini API (ai.google.dev)
Model: gemini-3-pro-image-preview
SDK: google-genai (Python)
Output: 1408 x 768 pixels, PNG
Character count: 5

Each character sheet shows three views on a white background: front face, three-quarter face, and full body with signature styling. These sheets were then used as reference images in every subsequent scene illustration to maintain visual consistency.

Characters designed:
- Eleanor Vance — young archivist, protagonist (inspired by young Joan Didion)
- Dean Ashworth-Crane — silver-haired antagonist in a tailored dark suit
- Professor Blackwood — wild-haired philosophy iconoclast in rumpled tweed
- Dr. Sarah Chen — precise, composed young academic in a dark blazer
- Thomas Mercer — weathered head custodian in a waxed jacket


◆ ILLUSTRATIONS — Google Gemini (27 images)

Service: Google AI Studio / Gemini API (ai.google.dev)
Model: gemini-3-pro-image-preview
SDK: google-genai (Python)
Output: 1376 x 768 pixels, 16:9, PNG
Image count: 27

Each image was generated by sending the Gemini model a composed prompt consisting of:
1. A universal style prefix (applied to all 27 images)
2. A scene-specific description (characters, setting, composition, mood)
3. Two architectural style anchor photographs (included in every call for tonal consistency)
4. Relevant character sheet(s) as visual references for the characters in each scene

The universal style prefix:
"Photorealistic cinematic still. Ashworth Palette: warm amber-gold tones for archive interiors and truth, cool slate-blue-grey for stone exteriors and institutional power. Rembrandt-style directional lighting — one strong source creating rich shadows. Shallow depth of field, clean photographic clarity. No illustration, no painting, no cartoon — this must look like a frame from a prestige television drama shot on 35mm film. Clean edges suitable for Veo 3 animation. 16:9 widescreen."

The two style anchor photographs, included in every API call:
- Duke Humfrey's Library, Bodleian Library, Oxford — warm amber interior, medieval bookcases, golden lamplight
- Durham Cathedral cloisters — cool grey stone Gothic corridor, filtered daylight


◆ ANIMATIONS — Google Veo 3 (9 scenes)

Service: Google AI Studio / Veo API (ai.google.dev)
Model: veo-3.0-generate-001
SDK: google-genai (Python)
Clip duration: 8 seconds each
Aspect ratio: 16:9
Person generation: allow_adult
Delivery: Async operation polling (15-second intervals, 10-minute timeout)

9 animations were generated from still images using image-to-video generation, with detailed per-scene motion prompts:

Tier 1 — CRITICAL (opening / climax / ending):
  #0 Title card (loopable) — Slow push-in toward glowing archive windows. Clouds drift, amber light flickers.
  #16 Subbasement descent — Flashlight sweeps down stone stairs. Dust swirls, cobwebs sway, water drips.
  #18 Grandmother's file — Flashlight trembles. A tear tracks down her cheek. Filing cabinets loom.
  #26 Final smile — The smile spreads slowly from mouth to eyes. Golden light intensifies.

Tier 2 — HIGH IMPACT:
  #3 UV palimpsest discovery — UV light flickers, ghost text shimmers and pulses. Eyes widen.
  #9 Toska at window (loopable) — Twilight shifts. Rain streaks down old glass.
  #20 Confrontation across desk — Near-stillness. Crystal catches glints. Jaw tightens.
  #24 Portrait ceremony — Slow push-in on granddaughter's face. Warm gallery light catches moisture in eyes.

Tier 3 — ATMOSPHERIC:
  #23 East wing restored (loopable) — Golden morning light through stained glass. Coloured patterns shift across stone.


◆ VIDEO ASSEMBLY — ffmpeg

Tool: ffmpeg (ffmpeg.org)
Encoding: H.264 (libx264), CRF 18, "fast" preset
Resolution: 1280 x 720 (720p), 24 fps
Pixel format: yuv420p

The video was assembled from segments, one per illustration, with timing derived from the audiobook's embedded chapter markers. Each chapter's duration was divided equally among its assigned images.

Visual treatment:
- All images receive Ken Burns pan/zoom treatment (source images upscaled to 5120px, four presets cycling: zoom_in, pan_right, zoom_out, pan_left)
- The 9 animated scenes use the "painting comes alive" technique: still image with Ken Burns plays, then crossfades (1.5-second xfade transitions) into the 8-second animation clip, then back to the still
- Quiz cards use gentle zoom with reduced range (0.05) for text readability
- Chapter markers muxed from the M4B for YouTube chapter support


◆ THUMBNAIL

Service: Google Gemini API
Model: gemini-3-pro-image-preview
Output: 1376 x 768 pixels, PNG

Eleanor holding a UV lamp over ancient parchment, revealing hidden ghost text. Gothic archive setting, warm amber desk lamp contrasts with cool blue-violet UV glow. Generated with the same style anchors and character sheet reference used for story illustrations.


━━━━━━━━━━━━━━━━━━━━━━━━
CHAPTERS
━━━━━━━━━━━━━━━━━━━━━━━━

00:00 Title
00:06 Part I — The Nascent Discovery
02:45 Part II — The Characters Emerge
06:09 Part III — The Conspiracy Deepens
09:29 Part IV — The Iconoclast's Warning
11:32 Part V — The Gathering Storm
14:08 Part VI — The Revelation
16:43 Part VII — The Confrontation
21:53 Part VIII — The Aftermath
26:39 Part IX — Epilogue: Five Years Later
30:18 Vocabulary Review


━━━━━━━━━━━━━━━━━━━━━━━━
SCENE-BY-SCENE ANNOTATIONS
━━━━━━━━━━━━━━━━━━━━━━━━

Each timestamp corresponds to an AI-generated illustration. Scenes marked with [ANIMATED] include Veo 3 animation clips blended into the Ken Burns still.

00:00 — TITLE CARD [ANIMATED]
  Gothic university quadrangle at dusk. Warm amber light glows from tall arched archive windows. Stone facade darkens to slate-grey. A distant figure crosses the empty quad.
  Animation: Very slow push-in. Amber light flickers. Clouds drift. Atmospheric and glacial.

00:10 — CORRIDORS AND STAINED GLASS
  Eleanor walks through a Gothic stone corridor. Stained glass casts lambent coloured light across flagstones. Tenebrous atmosphere.
  References: Eleanor character sheet, Durham Cathedral cloisters

00:55 — ELEANOR AT THE ARCHIVE DESK
  Eleanor in the moribund section of the library, reading the founder's 1887 journal by green desk lamp. Warm amber light, dusty shadows.
  References: Eleanor character sheet, Chetham's Library

01:45 — UV PALIMPSEST DISCOVERY [ANIMATED]
  Close-up of hands holding old parchment under UV light. Hidden ghost text shimmers beneath surface writing. Eleanor's face lit blue-violet from below.
  Animation: UV light flickers. Ghost text pulses in and out. Eyes widen. Dust motes drift through the beam.

02:55 — DEAN AT CONVOCATION
  Dean Ashworth-Crane at a stone podium in the Gothic quadrangle. Silver hair, dark suit, pearl earrings. Cool institutional light.
  References: Dean character sheet

03:45 — BLACKWOOD'S LECTURE
  Professor Blackwood gestures passionately in a lecture hall. Wild grey eyebrows raised, crooked glasses, mouth open mid-argument. Students bewildered and entertained.
  References: Blackwood character sheet

04:35 — CHEN IN THE FACULTY LOUNGE
  Dr. Sarah Chen alone at a table. Precise black bob, dark blazer, leather portfolio. Carefully neutral expression. Composition emphasises isolation.
  References: Chen character sheet

05:35 — MERCER IN THE EAST WING
  Thomas Mercer stands in a dilapidated Gothic corridor. Peeling plaster, rusted scaffold, water stains. Keys at belt, torch in pocket. Guarded, watchful.
  References: Mercer character sheet

06:20 — NIGHT INVESTIGATION
  Eleanor works alone late at night. Documents and financial records everywhere. Handwritten timeline on corkboard. Warm desk lamp, obsessive focus.
  References: Eleanor character sheet, Duke Humfrey's Library

07:35 — TOSKA AT THE WINDOW [ANIMATED]
  Eleanor silhouetted at a mullioned window against crepuscular sky. Blue-grey twilight. Faint reflection in old glass. Deep spiritual anguish.
  Animation: Light shifts outside. Rain begins to streak down the glass. Atmospheric stillness.

08:25 — CHEN AND ELEANOR
  Two women lean toward each other in hushed, intense private conversation. Chen's composure has cracked. Untouched tea cups between them.
  References: Chen and Eleanor character sheets

09:40 — BLACKWOOD'S WARNING
  Blackwood and Eleanor in a narrow aisle between library shelves. His bombastic manner replaced by genuine concern. Conspiratorial, urgent.
  References: Blackwood and Eleanor character sheets, Duke Humfrey's Library

10:45 — GOTHIC ARCHWAY
  Eleanor in a Gothic stone archway — warm amber archive light behind, cool grey rain-slicked quad ahead. A threshold between two worlds.
  References: Eleanor character sheet, Durham Cathedral cloisters

11:40 — BUILDING THE CASE
  Eleanor photographs documents. Timeline covering a wall connected with red thread. Colour-coded notes. Weeks of methodical work.
  References: Eleanor character sheet

12:35 — MERCER IN PENUMBRAL CORRIDOR
  Mercer at evening in the dilapidated east wing. Penumbral light. Large rough hands, keys catching a glint. A man who has stood here for forty years.
  References: Mercer character sheet

13:35 — THE KEY HANDOVER
  Close-up: a large rough hand pressing an ornate brass key into a smaller ink-stained hand. The weight of what it represents.
  References: Mercer and Eleanor character sheets

14:20 — SUBBASEMENT DESCENT [ANIMATED]
  Eleanor descends narrow stone stairs into stygian darkness. Flashlight beam reveals rusted pipes, damp brick, cobwebs.
  Animation: Flashlight sweeps. Shadows move across walls. Dust swirls. Water drips catching light. Tension builds.

15:05 — THE FILING CABINET ROOM
  Hidden sub-basement room. Olive-green filing cabinets with decades of dates. Yellowed documents, photographs, magnetic tape reels. Archaeological uncovering.
  References: Eleanor character sheet

16:05 — GRANDMOTHER'S FILE [ANIMATED]
  Eleanor on the concrete floor clutching an open folder labelled "VANCE, M. — NEUTRALIZATION." Tears, harsh upward flashlight shadows.
  Animation: Flashlight trembles. A tear catches the light. Shoulders rise and fall. Filing cabinets utterly still.

16:55 — THE DEAN'S OFFICE
  Wide establishing shot. Renaissance paintings, mahogany desk, crystal decanters, plush carpets. Wealth displayed as authority.

18:35 — CONFRONTATION ACROSS THE DESK [ANIMATED]
  Eleanor and the Dean face each other across the mahogany desk. Folder on the surface. Standing vs. sitting. Moral authority vs. institutional power.
  Animation: Near-stillness. Crystal catches glints. Fingers press down. Jaw tightens. Tension through absence of movement.

20:35 — THE MASK DROPS
  Close-up of the Dean. Composure cracked — gracious mask fallen to reveal something harder, colder. Jaw set, eyes narrowed. Rembrandt lighting.
  References: Dean character sheet

22:05 — SCANDAL BREAKS
  University facade with media vehicles, TV cameras, reporters, police. Ancient stone dignity vs. modern media chaos.

24:05 — EAST WING RESTORED [ANIMATED]
  Newly restored Gothic reading room. Golden morning light through stained glass windows. Clean stonework, gleaming shelves. Scholars at work.
  Animation: Light shifts. Coloured patterns move across stone floor. Dust motes float. A page turns. Light intensifies.
  References: Duke Humfrey's Library

25:35 — PORTRAIT CEREMONY [ANIMATED]
  Eleanor before her grandmother's newly unveiled portrait. Pride and grief. Wild-haired Blackwood in an unusually clean jacket in the audience.
  Animation: Slow push-in. Gallery light catches moisture in her eyes. Past and present connect.
  References: Eleanor and Blackwood character sheets

26:50 — VIENNA KEYNOTE
  Eleanor at a modern glass podium in a conference auditorium. Stage lighting, packed audience. No longer the archivist's cardigan — sharper, more confident.
  References: Eleanor character sheet

29:05 — FINAL SMILE [ANIMATED]
  Close-up of Eleanor in warm golden light. A rare, genuine, transformative smile. Dark eyes bright with memory and hope.
  Animation: Smile spreads from mouth to eyes. Light intensifies. Hair moves in a breeze. Unhurried, luminous.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CHARACTERS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Eleanor Vance — Young archivist at a fictional English university. Angular bone structure, olive skin, large dark eyes, wavy dark brown hair. Character design inspired by the young Joan Didion — "her daughter, not a copy." Quiet intensity, scholarly determination. Her visual journey tracks from cardigan-and-messenger-bag archivist to keynote speaker in Vienna.

Dean Victoria Ashworth-Crane — University Dean and descendant of the founding family. Silver-white hair in an elegant chignon, pale blue eyes, pearl earrings, dark tailored suits. Patrician beauty deployed as institutional armour. Her visual design emphasises the contrast between cultivated grace and the corruption beneath.

Professor Alastair Blackwood — Philosophy professor and campus iconoclast. Wild grey hair, enormous eyebrows, crooked glasses, rumpled tweed jacket. Chaotic energy concealing genuine scholarship and moral courage.

Dr. Sarah Chen — Young academic in the university's governance office. Precise chin-length black bob, dark blazer, leather portfolio. Composed, precise, taking up remarkably little space. Her cracking composure in the conversation scene with Eleanor signals the turning point.

Thomas Mercer — Head custodian, forty years in the east wing. Weathered face, blue work shirt, waxed green jacket, heavy ring of keys. Stooped but solid. A man who has watched and waited, and finally acts by handing Eleanor the key.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
REFERENCE IMAGES USED IN PRODUCTION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

4 architectural photographs from Wikimedia Commons (public domain) were used as visual reference anchors during AI image generation:

STYLE ANCHORS (included in every API call):
  01 — Duke Humfrey's Library Interior, Bodleian Library, Oxford
       Wikimedia Commons: File:Duke_Humfrey's_Library_Interior_6
       Warm amber interior — medieval bookcases, golden light
  03 — Centre of Cloisters, Durham Cathedral
       Wikimedia Commons: File:Centre_of_Cloisters,_Durham_Cathedral
       Cool grey stone Gothic corridor — filtered daylight

ADDITIONAL REFERENCES:
  02 — Duke Humfrey's Library Interior 2, Bodleian Library, Oxford
       Wikimedia Commons: File:Duke_Humfrey's_Library_Interior_2
  04 — Chetham's Library Reading Room, Manchester
       Wikimedia Commons: File:Chethams_Library_Reading_Room

CHARACTER INSPIRATION:
  Photographs of the young Joan Didion (public-domain/editorial) were used as input reference for generating Eleanor Vance's character sheet, with explicit labelling: "this woman is the character's MOTHER — create the daughter." The resulting character is original.


━━━━━━━━━━━━━━━━━━━━━━━━
TAGS
━━━━━━━━━━━━━━━━━━━━━━━━

vocabulary, rare english words, vocabulary in context, advanced english vocabulary, audiobook, university corruption, academic thriller, gothic architecture, palimpsest, archival fiction, contemporary fiction, AI generated art, AI narration, claude code, elevenlabs, google gemini, veo 3, text to speech, vocabulary story, learn english, immersive learning


━━━━━━━━━━━━━━━━━━━━━━━━
UPLOAD SETTINGS
━━━━━━━━━━━━━━━━━━━━━━━━

Category: Education
Language: English
License: Creative Commons — Attribution (CC BY)
Visibility: Public
Comments: Enabled
