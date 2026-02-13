# ElevenLabs Text-to-Speech API Reference
## Comprehensive Guide for Audiobook Narration with `eleven_multilingual_v2`

Last Updated: 2026-02-11

---

## Quick Reference

### Recommended Voice Settings for Different Content

| Content Type | Stability | Similarity Boost | Style | Speed | Notes |
|--------------|-----------|------------------|-------|-------|-------|
| **Standard Narration** | 50-70 | 75 | 0 | 1.0 | Balanced, consistent delivery |
| **Dialogue (Emotional)** | 30-50 | 75 | 0.1-0.3 | 0.9-1.1 | Allow emotional range |
| **Dialogue (Consistent Character)** | 60-80 | 75 | 0 | 1.0 | Lock in character voice |
| **Dramatic Scenes** | 30-50 | 75 | 0.2-0.4 | 0.9-1.0 | Higher expressiveness |
| **Reflective/Contemplative** | 50-60 | 75 | 0-0.1 | 0.8-0.9 | Slower, thoughtful pacing |
| **Action/Urgent** | 40-50 | 75 | 0.1-0.2 | 1.1-1.2 | Faster pace, some variation |

### Essential SSML Tags (Supported on v2)

```xml
<break time="1.5s" />          <!-- Pause up to 3 seconds -->
<phoneme alphabet="cmu" ph="HH EH1 L OW0">hello</phoneme>  <!-- Custom pronunciation (English only, Flash/Turbo v2) -->
```

### Most Important Punctuation Effects

- **Period (.)** → Full pause, sentence completion
- **Comma (,)** → Brief pause, natural breath
- **Semicolon (;)** → Medium pause, between sentence parts
- **Em-dash (—)** → Pause with continuation expectation
- **Ellipsis (...)** → Hesitation, trailing off, emotional weight
- **Exclamation (!)** → Excitement, emphasis, volume increase
- **Question (?)** → Rising intonation
- **ALL CAPS** → Strong emphasis, shouting effect
- **Quotation marks ("")** → May add stress/emphasis

---

## 1. Voice Settings / Sliders

### Overview

Voice settings control the behavior and expressiveness of generated speech. All settings can be overridden per-request via the API's `voice_settings` object.

### Individual Parameters

#### **Stability** (Range: 0-100, typically 0.0-1.0 in API)

**What it does:**
- Controls voice consistency and randomness between generations
- Lower values = broader emotional range, more variation, more expressive
- Higher values = more monotonous, more consistent, less variation

**Effects:**
- **Too Low (<30):** Voice may speak too quickly, produce odd/overly random performances, or introduce instability
- **Optimal (50-70):** Balanced consistency with natural emotional variation
- **Too High (>80):** Monotonous delivery with limited emotion

**Recommended Ranges:**
- **Audiobook narration:** 60-70 (consistent narrator voice)
- **Character dialogue:** 30-50 (allow emotional responsiveness)
- **Dramatic scenes:** 30-50 (expressive performance)
- **Reflective passages:** 50-60 (stable but not flat)

---

#### **Similarity Boost (use_speaker_boost)** (Range: 0-100, typically 0.0-1.0 in API)

**What it does:**
- Controls how closely AI adheres to the original voice characteristics
- Boosts similarity to the original speaker

**Effects:**
- Higher values = closer match to source voice
- Increases computational load and latency

**Recommended Ranges:**
- **Standard usage:** 75 (most common setting)
- **Maximum fidelity:** 85-100 (when source match is critical)
- **Faster processing:** 50-70 (when latency is a concern)

---

#### **Style (Style Exaggeration)** (Range: 0-100, typically 0.0-1.0 in API)

**What it does:**
- Amplifies the style of the original speaker
- Attempts to exaggerate characteristic speech patterns

**Effects:**
- Consumes additional computational resources
- Increases latency when set above 0
- Can reduce voice stability
- Makes model slightly less predictable

**Recommended Ranges:**
- **Standard narration:** 0 (most common, most stable)
- **Subtle emotion:** 0.1-0.3 (audiobook narration with nuance)
- **Dramatic dialogue:** 0.2-0.4 (emotional scenes)
- **Maximum expressiveness:** 0.4-0.6 (use sparingly, less stable)

**Important:** Keep at 0 unless you specifically need exaggerated style, as it trades stability for expressiveness.

---

#### **Speed** (Range: 0.7-1.2 in API, default 1.0)

**What it does:**
- Adjusts speech rate directly
- Values below 1.0 slow down speech
- Values above 1.0 speed up speech

**Effects:**
- Most natural conversations: 0.9-1.1x
- Slower speech can increase comprehension for complex content
- Faster speech can convey urgency or energy

**Recommended Ranges:**
- **Standard narration:** 1.0 (natural baseline)
- **Contemplative/reflective:** 0.8-0.9 (slower, thoughtful)
- **Complex information:** 0.9-1.0 (allow time to process)
- **Dialogue (routine):** 0.9-1.1 (natural conversation)
- **Action/urgent scenes:** 1.1-1.2 (faster pacing)
- **Dramatic emphasis:** 0.7-0.9 (slow for weight)

---

### How Settings Interact

**Non-Deterministic Nature:**
- ElevenLabs models are non-deterministic by default
- Even with identical settings, outputs may vary slightly
- Settings function as ranges, determining the breadth of randomization

**Key Interactions:**
1. **Stability + Style:** Low stability + high style = maximum expressiveness but least predictable
2. **Stability + Speed:** High stability + slower speed = very controlled, deliberate delivery
3. **Similarity Boost + Computational Load:** Higher similarity + higher style = increased latency
4. **Style + Stability Trade-off:** Increasing style reduces stability inherently

**Most Common Combination:**
- Stability: 50
- Similarity: 75
- Style: 0
- Speed: 1.0

This provides balanced, consistent output suitable for most narration use cases.

---

## 2. Text Formatting Effects on Speech

### Punctuation

#### **Period (.)**
- **Effect:** Full pause before next sentence, completion signal, intonation drops
- **Duration:** Longest standard pause (except ellipsis)
- **Use:** Mark clear sentence boundaries, ensure natural breathing points

#### **Comma (,)**
- **Effect:** Brief pause, natural breath point, maintains continuation
- **Duration:** Short pause
- **Use:** Natural speech rhythm, list items, clause separation
- **Tip:** Ensures voice takes natural breaths in long sentences

#### **Semicolon (;)**
- **Effect:** Medium pause between sentence parts
- **Duration:** Longer than comma, shorter than period
- **Use:** Connect related independent clauses, create measured pacing

#### **Colon (:)**
- **Effect:** Pause with anticipation of what follows
- **Duration:** Similar to semicolon
- **Use:** Introduce lists, explanations, or elaborations

#### **Em-dash (—) / En-dash (–)**
- **Effect:** Pause with continuation expectation, interruption or emphasis
- **Duration:** Similar to comma but with different tonal quality
- **Use:** Interruptions, sudden shifts in thought, parenthetical information
- **Tip:** Use multiple dashes (-- --) for longer pauses
- **Note:** Simple dash (-) or em-dash (—) provide consistent output

#### **Ellipsis (...)**
- **Effect:** Creates noticeable pause, signals hesitation, trailing off, or continuation
- **Duration:** Can be longer than period
- **Adds:** Hesitation or nervousness to voice, emotional weight
- **Use:** Dramatic moments, uncertainty, unfinished thoughts, suspense
- **Tip:** Powerful for amplifying sad or dramatic moments

#### **Exclamation Mark (!)**
- **Effect:** Conveys excitement, emphasis, shouting, increased volume
- **Intonation:** More energetic, raised pitch
- **Use:** Emotional outbursts, commands, emphatic statements

#### **Question Mark (?)**
- **Effect:** Rising intonation at end of phrase
- **Use:** Questions, uncertainty, seeking confirmation

### Paragraph Breaks

**Effect:**
- Introduce clear pause and reset in intonation
- Natural breathing point longer than period pause
- Signals topic or speaker transition
- Particularly useful for natural narration flow

**Considerations:**
- Occasional glitches or sharp breaths may occur between paragraphs
- If artifacts appear, regenerate the preceding paragraph to resolve
- New paragraphs provide prosodic reset, preventing run-on delivery

### Capitalization and Formatting

#### **ALL CAPS**
- **Effect:** Strong emphasis, signals loudness or shouting
- **Use:** Emphasis on specific words, excitement, urgency
- **Example:** "It was a VERY long day."

#### **Quotation Marks ("")**
- **Effect:** May add stress or emphasis to enclosed words
- **May influence:** Delivery tone, suggesting dialogue or special treatment
- **Use:** Dialogue attribution, ironic emphasis, special terms

#### **Italics, Bold, Underline**
- **Effect:** Text may be normalized to plain text for audio compatibility
- **Limitation:** Traditional markdown formatting (italics, bold) may not be preserved
- **Alternative:** Use CAPS, quotation marks, or audio tags (v3) for emphasis

### Dialogue Formatting

**Quotation Marks and Dialogue:**
- Quotation marks can influence delivery to sound more conversational
- Model interprets dialogue context and adjusts tone naturally
- Adding descriptive tags enhances performance: "she said excitedly"

**Best Practice:**
```
"I can't believe it!" she exclaimed, her voice trembling with excitement.

He paused, considering his words carefully. "That's... not what I expected."
```

Provide emotional and situational context through surrounding narration.

---

## 3. SSML and Tag Support

### Supported SSML Tags on v2 Models

#### **`<break>` Tag**
- **Syntax:** `<break time="1.5s" />`
- **Supported:** All ElevenLabs models EXCEPT Eleven v3
- **Maximum Duration:** 3 seconds
- **Behavior:** Creates natural pause (not inserted silence); AI understands context
- **Best Practice:** Most consistent way to add precise pauses programmatically
- **Warning:** Using too many break tags in a single generation can cause instability:
  - AI might speed up
  - May introduce additional noises or audio artifacts
  - Use sparingly and test for quality

**Example:**
```xml
She opened the door slowly. <break time="2.0s" /> The room was empty.
```

#### **`<phoneme>` Tag**
- **Syntax:** `<phoneme alphabet="cmu" ph="HH EH1 L OW0">hello</phoneme>`
- **Supported Alphabets:**
  - CMU Arpabet (recommended for best results)
  - International Phonetic Alphabet (IPA)
- **Supported Models:**
  - Eleven Flash v2
  - Eleven Turbo v2
  - Eleven English v1
- **NOT Supported:** Multilingual v2, v3
- **Language:** English only
- **Use:** Custom pronunciation for specific words
- **Important:** Phoneme tags only work for individual words; for multi-word names, create separate tags for each word

**Example (CMU Arpabet):**
```xml
The wizard's name was <phoneme alphabet="cmu" ph="Z AH0 L TH AA1 R">Zalthar</phoneme>.
```

**Stress Marking:**
- Ensure correct stress marking for multi-syllable words
- CMU Arpabet: 0 = no stress, 1 = primary stress, 2 = secondary stress

---

### NOT Supported SSML Tags

The following standard SSML tags are **NOT supported** by ElevenLabs v2 models:

- **`<prosody>`** (pitch, rate, volume control)
- **`<emphasis>`** (emphasis levels)
- **`<say-as>`** (interpret text as specific type)
- **`<voice>`** (voice switching within text)
- **`<sub>`** (substitution)

**Alternative:** Use ElevenLabs' proprietary Audio Tags system (available in v3 model only).

---

### Alternative Pronunciation Methods

When phoneme tags aren't supported or suitable:

#### **Alias Tags**
- Use alternate spellings or phrases that produce desired pronunciation
- Available for all models
- Works for non-English languages (unlike phoneme tags)

**Example:**
```
CEO → "C E O" or "see-ee-oh"
NASA → "N A S A" or "Nasa"
```

#### **Pronunciation Dictionaries**
- Upload .PLS (Pronunciation Lexicon Specification) or .TXT files
- Available in Studio, Dubbing Studio, and via API
- Specify word-pronunciation pairs
- Supports CMU Arpabet and IPA
- Maximum 3 dictionaries per request
- **Case Sensitive:** Include acronyms with and without capitals

**Example .PLS format:**
```xml
<?xml version="1.0" encoding="UTF-8"?>
<lexicon version="1.0" alphabet="ipa" xml:lang="en">
  <lexeme>
    <grapheme>Zalthar</grapheme>
    <phoneme>zælθɑr</phoneme>
  </lexeme>
</lexicon>
```

**Dictionary Priority:**
- Checked from start to end
- Only first matching replacement is used

---

## 4. API Parameters for Prosody Continuity

When chunking long-form content (like audiobooks), maintaining prosody and flow between segments is critical.

### `previous_text` Parameter

**Type:** String
**Purpose:** Provides context from text that came before the current request

**How it works:**
- Model uses previous text to understand conversational flow
- Influences continuity and prosody in current generation
- Helps maintain consistent tone and pacing across chunks

**Recommended length:**
- Include at least the last 1-2 sentences from previous chunk
- More context = better continuity, but diminishing returns
- Balance context with API limits

**Example:**
```python
# Chunk 1
text_1 = "The sun was setting over the mountains. A cool breeze swept through the valley."

# Chunk 2
text_2 = "She stood at the edge, looking down at the distant river."
previous_text = "A cool breeze swept through the valley."  # Last sentence of Chunk 1
```

---

### `next_text` Parameter

**Type:** String
**Purpose:** Provides context from text that comes after the current request

**How it works:**
- Influences continuity in current generation by knowing what follows
- Helps model adjust ending prosody to flow naturally into next segment
- Prevents abrupt tonal shifts at chunk boundaries

**Recommended length:**
- Include at least the first 1-2 sentences of next chunk
- Helps model prepare prosodic contour for continuation

**Example:**
```python
# Chunk 2
text_2 = "She stood at the edge, looking down at the distant river."
next_text = "The water glittered like scattered diamonds in the fading light."  # First sentence of Chunk 3
```

---

### `previous_request_ids` Parameter

**Type:** Array of strings (max 3)
**Purpose:** Maintains audio-level continuity using actual generated audio from previous requests

**How it works:**
- References request IDs from prior generations
- Model uses actual audio characteristics (pitch, tone, energy) from those generations
- More robust than text-only continuity
- Useful for regenerating specific segments while maintaining flow

**Use Case:**
When regenerating a problematic chunk while preserving natural transitions.

**Example:**
```python
# You generated 3 chunks with request IDs: req_001, req_002, req_003
# Chunk 2 (req_002) has a mispronunciation
# Regenerate Chunk 2 with audio-level continuity:

previous_request_ids = ["req_001"]  # Chunk 1
next_request_ids = ["req_003"]      # Chunk 3
```

---

### `next_request_ids` Parameter

**Type:** Array of strings (max 3)
**Purpose:** Maintains audio-level continuity with subsequent generations

**How it works:**
- References request IDs from generations that follow
- Ensures current generation flows naturally into already-generated audio
- Particularly useful when regenerating middle sections

**Important:** If both `next_text` and `next_request_ids` are sent, `next_text` will be **ignored**.

---

### Best Practices for Chunked Narration

#### **1. Intelligent Chunk Boundaries**
- Split at natural boundaries: chapter breaks, scene transitions, paragraph ends
- Avoid splitting mid-sentence or mid-dialogue
- ElevenLabs has character limits per request (~4000 for most models, 10,000 for Multilingual v2)

#### **2. Overlap Strategy**
```python
# Provide overlapping context
chunk_1_text = "Full text of chunk 1..."
chunk_2_text = "Full text of chunk 2..."
chunk_3_text = "Full text of chunk 3..."

# When generating chunk 2:
previous_text = chunk_1_text[-200:]  # Last ~200 chars of chunk 1
next_text = chunk_3_text[:200]        # First ~200 chars of chunk 3
```

#### **3. Use Request IDs for Regeneration**
- Save request IDs from all generations
- When regenerating a segment, pass surrounding request IDs
- This maintains audio-level continuity better than text context alone

#### **4. Streaming with Continuity**
- Use streaming endpoints for real-time playback
- Still include previous_text/next_text or previous_request_ids/next_request_ids
- Maintains natural prosody flow even in streaming mode

#### **5. Model Selection for Long-Form**
- **Eleven Multilingual v2:** Best for audiobooks, 10,000 character limit, most stable on long-form
- **Flash v2.5 / Turbo v2.5:** 40,000 character limit, faster, lower cost, less emotional range

---

## 5. Writing Techniques for Better TTS Output

### Sentence Length

**Impact:**
- Very short sentences: Choppy, staccato delivery
- Very long sentences: Risk of rushed delivery, loss of natural breathing
- Optimal: Varied sentence length mirrors natural speech

**Best Practices:**
- **Standard narration:** 15-25 words per sentence
- **Dramatic impact:** Use shorter sentences (5-10 words)
- **Contemplative passages:** Longer, flowing sentences (20-30 words)
- **Dialogue:** Vary naturally; people speak in fragments and longer thoughts
- **Prompts longer than 250 characters** recommended for best consistency
- Very short prompts may lead to inconsistent or abrupt outputs

**Example:**
```
❌ Too Uniform:
"She walked to the door. She opened it slowly. She looked outside. She saw nothing."

✅ Better:
"She walked to the door and opened it slowly. The hallway was empty, silent. Nothing moved."
```

---

### Writing Natural Dialogue

**Techniques:**

#### **1. Use Contractions**
```
❌ "I do not know what you are talking about."
✅ "I don't know what you're talking about."
```

#### **2. Include Filler Words (Sparingly)**
```
"Well, I guess... I mean, maybe we could try it?"
```

#### **3. Fragments and Interruptions**
```
"I was thinking—"
"Don't."
"But if we—"
"I said no."
```

#### **4. Provide Emotional Context**
```
❌ "I'm fine," she said.
✅ "I'm fine," she said, her voice trembling with barely contained anger.
```

#### **5. Use Action Beats**
```
He paused, running his hand through his hair. "I don't know what to tell you."
```

#### **6. Emotional Context Through Narration**
Models interpret emotional context directly from the text input. Adding descriptive text like "she said excitedly" or using exclamation marks will influence the speech emotion. Introduce the scene or emotion through narration if needed, not just through tags.

---

### Signaling Tone Changes

**Through Text Structure:**

#### **1. Sentence Length**
- Short sentences = tension, urgency, impact
- Long sentences = calm, contemplation, detail

#### **2. Punctuation Choice**
```
Calm: "He considered the options carefully."
Urgent: "Run. Now!"
Uncertain: "Maybe... if we had more time..."
```

#### **3. Paragraph Breaks**
- New paragraph = tonal reset
- Use breaks to signal shifts: action to reflection, dialogue to narration

#### **4. Capitalization**
```
"I said STOP!"
```

#### **5. Descriptive Context**
```
Before:
The room fell silent. When he finally spoke, his voice was barely a whisper.

After:
"I know what you did."
```

---

### Handling Special Text Types

#### **Names**
**Problem:** Unusual names may be mispronounced

**Solutions:**
1. **Phonetic spelling:** Provide pronunciation guide in text (then remove for final)
2. **Phoneme tags:** Use `<phoneme>` for Flash/Turbo v2 (English only)
3. **Pronunciation dictionary:** Upload .PLS file with correct pronunciations
4. **Alternative spelling:** Use phonetic approximation
   ```
   Zalthar → "Zahl-thar" (first generation, then use dictionary)
   ```
5. **For multi-word names:** Create separate phoneme tags for each word

#### **Foreign Words**
**Problem:** May be pronounced incorrectly or in wrong language

**Solutions:**
1. **Write out phonetically** in target language
2. **Use language_code parameter** to enforce specific language pronunciation
3. **Pronunciation dictionary** with IPA or alternate spelling
4. **Phoneme tags (IPA or CMU):** Only work for English; for other languages, use alias tags
5. **Use properly cloned voices** in desired languages to reduce mispronunciation

#### **Numbers**
**Problem:** Numbers can be ambiguous (dates, currency, quantities)

**Best Practice:** Avoid writing numbers as digits or using symbols. Write out numbers in text form.

**Examples:**
```
❌ "$1,000,000"
✅ "one million dollars"

❌ "01/02/2023"
✅ "January second, twenty twenty-three" or "the first of February, twenty twenty-three"

❌ "3:45 PM"
✅ "three forty-five PM" or "a quarter to four in the afternoon"

❌ "555-1234"
✅ "five five five, one two three four"
```

**Text Normalization:**
- Enabled by default for most models
- Automatically spells out numbers, dates, currency
- **Multilingual v2:** Better at naturalizing numbers (larger model generalizes better)
- **Flash v2.5:** Normalization disabled by default for low latency (Enterprise can enable via `apply_text_normalization` parameter)
- Adds processing latency
- Different models handle numbers differently

**API Parameter:**
```json
"apply_text_normalization": "auto" // "on", "off", or "auto"
```

#### **Dates**
```
❌ "12/25/2025"
✅ "December twenty-fifth, twenty twenty-five"
```

#### **Acronyms**
**Problem:** May be read as words or spelled out incorrectly

**Solutions:**
1. **Space letters:** "N A S A" or "F B I"
2. **Phonetic spelling:** "Nasa" vs. "N.A.S.A."
3. **Pronunciation dictionary:** Specify pronunciation
4. **Alias tags:** For models without phoneme support
5. **Case variations:** PLS files are case sensitive; include both "NASA" and "Nasa"
6. **Various typography tricks:** Capital letters, dashes, apostrophes, or single quotation marks around letters

**Examples:**
```
CEO → "C E O" or "chief executive officer"
USA → "U S A" or "United States"
ASAP → "A S A P" or "as soon as possible"
```

---

### Avoiding Common TTS Artifacts

#### **1. Mispronunciation**

**Prevention:**
- Use **Studio** instead of raw API for easier regeneration of problem segments (minimizes mispronunciation issues in longer text sections)
- Specify pronunciation for character names, brands, and unusual terms
- Upload pronunciation dictionaries (.PLS or .TXT)
- Use properly cloned voices in target languages
- Test names and special terms before full generation
- Use Studio to regenerate specific sections without redoing entire text

**Correction:**
- Regenerate preceding paragraph if glitch occurs
- Use phoneme tags (Flash/Turbo v2)
- Use alias tags or phonetic approximations

#### **2. Flat Delivery**

**Prevention:**
- Lower stability (30-50 for expressive content)
- Add emotional context in narration: "she asked, her voice trembling"
- Use punctuation strategically (ellipsis for hesitation, exclamation for energy)
- Vary sentence length and structure
- Use dialogue tags and action beats

**For v3 (not Multilingual v2):**
- Use audio tags: `[nervously]`, `[excited]`, `[whispers]`
- Delivery isn't locked to default pacing
- Tags give access to subtle cues: pauses & breaks, speed cues, hesitation & rhythm, emphasis

#### **3. Rushing / Poor Pacing**

**Prevention:**
- Use `<break>` tags for explicit pauses (up to 3 seconds)
- Strategic punctuation: periods, ellipses, em-dashes
- Paragraph breaks for longer pauses and intonation reset
- Slow speed parameter (0.8-0.9) for contemplative content
- Avoid very long sentences without commas
- Include natural breathing points
- Control pace down to word level (v3)

**Correction:**
- Add commas and periods to create breathing room
- Insert `<break>` tags at transitions
- Adjust speed parameter lower (0.9)
- Break long paragraphs into shorter segments

**Studio Feature:**
- Adjust timing between paragraphs manually
- Add pauses before/after subheadings (0.5s recommended)

#### **4. Instability / Voice Changes**

**Problem:** Voice suddenly whispers, changes accent, or breaks

**Causes:**
- Stability set too low
- Too many `<break>` tags (AI might speed up or introduce noise artifacts)
- Style parameter set too high
- Inconsistent or unusual text formatting

**Prevention:**
- Raise stability (60-70 for consistent narration)
- Keep style at 0 or very low
- Use `<break>` tags sparingly (limit to 3-5 per generation)
- Ensure clean, consistent text formatting
- Use same voice_settings across related chunks

#### **5. Unnatural Emphasis**

**Prevention:**
- Avoid excessive ALL CAPS
- Use quotation marks judiciously
- Provide context rather than typographic gimmicks
- Trust model's contextual understanding

---

## 6. Model Differences

### Comparison: Multilingual v2 vs. Other Models

| Feature | Multilingual v2 | Flash v2.5 | Turbo v2.5 | Eleven v3 |
|---------|----------------|------------|------------|-----------|
| **Character Limit** | 10,000 | 40,000 | 40,000 | 5,000 |
| **Languages** | 29 | 32 | 32 | 70+ |
| **Latency** | Higher (~300ms+) | Ultra-low (~75ms) | Medium (~250-300ms) | Higher |
| **Emotional Range** | High | Moderate | Moderate | Highest |
| **Cost per Character** | Higher | 50% lower | Lower | Highest |
| **Stability (Long-Form)** | Excellent (most stable) | Good | Good | Good |
| **Multi-Speaker Dialogue** | Good | Good | Good | Excellent (native) |
| **SSML `<break>` Support** | ✅ Yes | ✅ Yes | ✅ Yes | ❌ No |
| **SSML `<phoneme>` Support** | ❌ No | ✅ Yes (English) | ✅ Yes (English) | ❌ No |
| **Audio Tags (v3)** | ❌ No | ❌ No | ❌ No | ✅ Yes |
| **Best Use Case** | Audiobooks, professional content | Real-time agents, bulk | Balanced speed/quality | Character dialogue, storytelling |

---

### Eleven Multilingual v2 (Recommended for Audiobooks)

**Strengths:**
- Most emotionally-aware speech synthesis model
- Natural, lifelike speech with high emotional range
- Consistent voice quality across 29 languages
- Most stable on long-form generations
- Superior quality for nuanced emotional content
- Maintains consistent voice personality across language switches
- Best for character voiceovers and professional content
- Ideal for multilingual projects requiring emotional nuance
- Produces natural, lifelike speech with high emotional range and contextual understanding
- Single AI voice can narrate an audiobook and naturally voice characters in different languages
- One narrator can generate dialogues for all characters (multi-speaker capability)

**Limitations:**
- Higher latency than Flash/Turbo models
- Higher cost per character
- 10,000 character limit (lower than Flash/Turbo)
- Does NOT support `<phoneme>` tags

**Ideal For:**
- Audiobook narration
- Character voiceovers
- Professional content requiring emotional depth
- Multilingual projects with consistent voice
- Long-form storytelling

**Concurrency Limits by Plan:**
- Free: 2
- Starter: 3
- Creator: 5
- Pro: 10
- Scale: 15
- Business/Enterprise: Elevated

---

### Flash v2.5

**Strengths:**
- Ultra-fast generation (~75ms latency)
- 40,000 character limit (4x Multilingual v2)
- 50% lower cost per character
- 32 languages
- Best for real-time agents, interactive applications, bulk processing
- Handles up to 40,000 characters at once (perfect for long descriptive passages)

**Limitations:**
- Lower emotional range and expressiveness
- Numbers NOT normalized by default (Enterprise can enable)
- Less nuanced performance

**Ideal For:**
- Real-time conversational AI agents
- Interactive applications
- Bulk processing
- Straightforward narration without dramatic performance
- Efficiency when generating large blocks of narration

---

### Turbo v2.5

**Strengths:**
- Balanced speed/quality (~250-300ms latency)
- 40,000 character limit
- 32 languages
- 3x faster generation for non-English languages
- 25% faster English generation
- Handles up to 40,000 characters at once

**Limitations:**
- Lower emotional range than Multilingual v2
- Turbo v2 is deprecated (use Flash v2 instead)

**Ideal For:**
- When latency matters but quality can't be sacrificed entirely
- Bulk processing with higher quality than Flash

---

### Eleven v3

**Strengths:**
- Highest emotional range and expressiveness
- Human-like, expressive speech generation
- Native multi-speaker dialogue capability
- Natural multi-speaker dialogue
- Audio Tags system for precise control: `[whispers]`, `[excited]`, `[nervous]`
- 70+ languages
- Natural character discussions and emotional dialogue
- Excels with character discussions, audiobook production, emotional dialogue
- Model interprets emotional context at deeper level
- Can follow emotional cues, tone shifts, and speaker transitions more naturally

**Limitations:**
- Alpha designation = less consistency at high expressiveness
- Lower character limit (5,000)
- Does NOT support SSML `<break>` or `<phoneme>` tags (use audio tags instead)
- Higher cost
- Higher latency
- Trade-offs: Lower character limit and "Alpha" designation means more inconsistency when pushing expressiveness high

**Ideal For:**
- Character dialogue with maximum expressiveness
- Emotional storytelling
- Multi-character scenes
- Most dramatic character dialogue
- When audio tags provide better control than SSML

**Note:** This guide focuses on Multilingual v2, but v3 may be preferable for specific dramatic dialogue segments.

---

### Model-Specific Features

| Feature | Model Availability |
|---------|-------------------|
| **SSML `<break>` Tag** | All models EXCEPT v3 |
| **SSML `<phoneme>` Tag** | Flash v2, Turbo v2, English v1 (English only) |
| **Audio Tags** | v3 only |
| **Text Normalization (Default)** | Multilingual v2, Turbo v2 (NOT Flash v2.5 by default) |
| **High Emotional Range** | Multilingual v2, v3 |
| **Low Latency** | Flash v2.5 |
| **Long Character Limit** | Flash v2.5, Turbo v2.5 (40k) |
| **Multi-Speaker Dialogue** | All models (native in v3) |

---

## 7. Advanced Techniques

### Using Multiple Voice Settings Within a Single Narration

**Scenario:** You want different voices or settings for narrator vs. characters, or for different emotional scenes.

#### **Strategy 1: Multi-Voice API (Same Request)**
- Use multi-voice selection to add different voices within the same paragraph
- Perfect for character dialogue with distinct voices
- Apply voice changes across multiple paragraphs at once

**Example:**
```python
# API supports assigning different voice_ids to segments
# Use multi-voice selection to add different voices within same paragraph
```

#### **Strategy 2: Separate Generations per Role**
- Generate narrator passages with one voice/settings
- Generate character dialogue with different voice/settings
- Combine audio in post-production

**Narrator Settings:**
```json
{
  "stability": 65,
  "similarity_boost": 75,
  "style": 0,
  "speed": 1.0
}
```

**Character Settings (Emotional):**
```json
{
  "stability": 35,
  "similarity_boost": 75,
  "style": 0.3,
  "speed": 1.05
}
```

#### **Strategy 3: Studio Multi-Voice Timeline**
- Use ElevenLabs Studio for timeline-based editing
- Apply voice changes across multiple paragraphs at once
- Assign distinct voices to each speaker from Voice Library
- Use color-coded voice system to visually organize which voice reads which paragraph

---

### Handling Chapter/Section Transitions

**Goal:** Signal clear breaks without awkward audio artifacts.

#### **Technique 1: Extended Pause with `<break>`**
```xml
End of chapter one. <break time="3.0s" /> Chapter Two. A New Beginning.
```

#### **Technique 2: Generate Chapters Separately**
- Generate each chapter as separate request
- Allows different voice settings per chapter if tone shifts
- Ensures clean start/end without artifacts
- Easier to regenerate problem chapters without affecting others

#### **Technique 3: Paragraph Break + Context**
```
...the door closed behind him.

[NEW PARAGRAPH / CHAPTER]

The next morning brought unexpected news.
```

- Natural intonation reset from paragraph break
- Narrative context signals transition

#### **Technique 4: Explicit Chapter Markers**
```
...and so the journey began.

Chapter Five. The Hidden Valley.

Three days had passed since...
```

- AI recognizes structural markers
- Provides natural prosodic reset

#### **Studio Approach:**
- Adjust timing between sections manually
- Add 0.5-1.0 second pauses at chapter boundaries
- Insert sound effects (music, ambient sound) on separate tracks
- Add 0.5-second pauses before and after subheadings to solve awkward transitions

---

### Creating Contrast Between Narration and Dialogue

**Goal:** Make narrator and character voices distinct without using different voice_ids.

#### **Technique 1: Text Structure Signals**

**Narrator:**
- Longer, flowing sentences
- More formal or literary language
- Descriptive, past tense

**Dialogue:**
- Shorter, fragmented sentences
- Contractions, colloquialisms
- Present tense feel, immediacy

**Example:**
```
The wind howled through the empty streets, carrying with it the scent of distant rain.

"You hear that?" Jake's voice cut through the silence.

"Yeah." Sarah pulled her coat tighter. "We should go."
```

#### **Technique 2: Punctuation Emphasis**

**Narrator:**
- Standard punctuation
- Commas for pacing

**Dialogue:**
- Em-dashes for interruptions
- Ellipses for hesitation
- Exclamations and questions
- Sentence fragments

#### **Technique 3: Descriptive Tags**

```
"I don't know what to tell you," he said quietly, his voice heavy with regret.

She laughed, a sharp, bitter sound. "Of course you don't."
```

- Tags guide emotional delivery
- Model adjusts tone automatically based on context

#### **Technique 4: Multi-Voice Selection (API)**
- Assign different voice_ids to narrator and characters
- Use same speaker for narrator across entire book
- Use different speakers for major characters

#### **Technique 5: Speed Variation**
- **Narrator:** Standard speed (1.0)
- **Fast-talking character:** Higher speed (1.1-1.2)
- **Slow, deliberate character:** Lower speed (0.85-0.9)

---

### Pacing Control for Different Scene Types

**Goal:** Adjust delivery speed and rhythm to match scene energy.

#### **1. Action Scenes**

**Characteristics:**
- Fast pacing
- Short sentences
- High energy
- Urgency

**Techniques:**
- **Speed:** 1.1-1.2
- **Stability:** 40-50 (allow some variation)
- **Style:** 0.1-0.2 (slight exaggeration)
- **Sentence structure:** Short, punchy sentences
- **Punctuation:** Periods for impact, minimal commas

**Example:**
```
The door exploded inward. Glass shattered. He dove left, rolled, came up firing. The first shot went wide. The second didn't.
```

#### **2. Reflective/Contemplative Scenes**

**Characteristics:**
- Slow pacing
- Thoughtful delivery
- Longer sentences
- Introspection

**Techniques:**
- **Speed:** 0.8-0.9
- **Stability:** 55-65 (consistent, measured)
- **Style:** 0-0.1 (subtle)
- **Sentence structure:** Longer, flowing sentences
- **Punctuation:** Commas, semicolons, ellipses for pauses

**Example:**
```
She stood at the window, watching the rain trace patterns on the glass. How long had it been... two years? Three? Time had a way of slipping through your fingers when you weren't paying attention.
```

#### **3. Dialogue-Heavy Scenes**

**Characteristics:**
- Natural conversational pace
- Back-and-forth rhythm
- Varied speeds per character

**Techniques:**
- **Speed:** 0.9-1.1 (natural conversation range)
- **Stability:** 35-50 (allow emotional responsiveness)
- **Style:** 0.1-0.3 (character personality)
- **Structure:** Fragments, interruptions, overlaps

**Example:**
```
"I told you—"
"You told me nothing."
"If you'd just listen—"
"I'm done listening."
```

#### **4. Tense/Suspenseful Scenes**

**Characteristics:**
- Measured, deliberate pacing
- Building tension
- Strategic pauses
- Controlled delivery

**Techniques:**
- **Speed:** 0.9-1.0
- **Stability:** 50-60 (controlled but not flat)
- **Style:** 0.1-0.2
- **Pauses:** Use `<break>` tags, ellipses, em-dashes
- **Sentence structure:** Varied, with short emphatic sentences

**Example:**
```
The footsteps stopped.

She held her breath, counting the seconds. One. Two. Three.

Nothing.

Then—a creak. Just outside the door.
```

#### **5. Emotional/Dramatic Scenes**

**Characteristics:**
- High emotional intensity
- Expressive delivery
- Varied pacing (slow for weight, fast for passion)

**Techniques:**
- **Speed:** 0.9-1.0 (or vary dynamically)
- **Stability:** 30-45 (maximum expressiveness)
- **Style:** 0.2-0.4 (amplify emotion)
- **Punctuation:** Exclamations, ellipses, CAPS for emphasis
- **Context:** Rich emotional descriptors

**Example:**
```
"Don't you dare," she whispered, her voice breaking. "Don't you DARE tell me you didn't have a choice."

He looked away. "I..."

"Say it. Say you chose this."

The silence stretched between them, unbearable.
```

---

### Layered Production Workflow (Studio)

**Advanced Multi-Track Approach:**

1. **Track 1: Main Narration**
   - Narrator voice with consistent settings
   - Stability: 65, Style: 0, Speed: 1.0
   - Keep stability set to "Robust" (high) to lock in voice characteristics

2. **Track 2: Character A Dialogue**
   - Distinct voice or adjusted settings
   - Stability: 40, Style: 0.2, Speed: 1.05
   - Lower stability to "Natural" or "Creative" so voice can respond to emotional tags

3. **Track 3: Character B Dialogue**
   - Different voice
   - Stability: 45, Style: 0.15, Speed: 0.95

4. **Track 4: Sound Effects**
   - Ambient sound, music transitions
   - Added via Studio's import feature
   - Layer music and sound effects on separate tracks

5. **Track 5: Pauses/Silence**
   - Strategic silence for dramatic effect
   - Adjust timing manually between paragraphs
   - Fine-tune timing down to individual sentences

**Studio Features:**
- Waveforms help visualize loudness for precise alignment across tracks
- Import external audio
- Surgical edits without regenerating everything

**Benefits:**
- Surgical edits without full regeneration
- Precise timing control
- Multi-voice management
- Cost-effective (only pay for regenerated fragments)
- Only charges for specific fragments you edit

---

### Intelligent Regeneration Strategy

**Scenario:** You have a mispronounced word in the middle of a 10,000 character chapter.

**Inefficient Approach:**
- Regenerate entire chapter
- Pay for 10,000 characters again
- Risk introducing new errors elsewhere

**Efficient Approach (Studio):**
1. Identify problem segment (e.g., single paragraph)
2. Edit only that paragraph's text (fix pronunciation with phonetic spelling or dictionary)
3. Regenerate only that paragraph
4. Pay only for that paragraph's characters
5. Maintain continuity automatically via Studio's timeline

**API Approach:**
1. Use `previous_request_ids` and `next_request_ids` to maintain audio continuity
2. Regenerate only problematic chunk
3. Splice corrected audio into full audiobook

---

### Using Seed Parameter for Consistency

**Use Case:** You want to regenerate the same text with identical output (e.g., A/B testing, reproducibility).

**API Parameter:**
```json
{
  "text": "Your text here",
  "voice_id": "voice_id_here",
  "seed": 42,
  "voice_settings": {
    "stability": 50,
    "similarity_boost": 75,
    "style": 0,
    "speed": 1.0
  }
}
```

**Behavior:**
- ElevenLabs makes **best effort** to sample deterministically
- Same seed + same parameters + same text → same result (usually)
- **Not guaranteed:** Subtle differences may still occur
- Determinism is not guaranteed
- Models are nondeterministic, but for consistency, you can use optional seed parameter
- For Text-to-Voice (voice design/remixing), same seed with same inputs produces same voice

**Best Practice:**
- Use seed when you need maximum consistency
- Keep all other parameters identical
- Test to verify reproducibility for your use case

---

### Output Format Selection

**Supported Formats:**
- MP3, WAV, PCM, Opus, µ-law, A-law

**MP3 Options:**
- 22.05kHz/16bit: 32kbps bitrate
- 44.1kHz/16bit: 32kbps, 64kbps, 96kbps, 128kbps (Free and Starter plans)
- 44.1kHz/16bit: 192kbps (Creator, Pro, Scale, Business plans)

**WAV:**
- 44.1kHz/16bit (Pro, Scale, Business tier subscribers)

**PCM:**
- 8kHz, 16kHz, 22.05kHz, 24kHz (Free, Starter, Creator plans)
- 44.1kHz, 48kHz (Pro, Scale, Business plans)

**Opus:**
- 48kHz sample rate at multiple bitrates (32, 64, 96, 128, 192 kbps)

**Other Formats:**
- µ-law: 8kHz sample rate
- A-law: 8kHz sample rate

**Format Naming Convention:**
- Formats represented as `codec_sample_rate_bitrate`
- Example: `mp3_22050_32` (MP3 with 22.05kHz at 32kbps)

**For Audiobook Production:**
Use highest quality format available on your plan:
1. `pcm_44100` or `pcm_48000` (WAV) - Pro tier or above
2. `mp3_44100_192` - Creator tier or above
3. `mp3_44100_128` - Any plan

Generate in PCM/WAV and convert to final distribution format in post-production for maximum quality preservation.

---

### Latency Optimization

**optimize_streaming_latency Parameter (DEPRECATED):**
- Accepts values 0-4
- **0:** Default mode (no latency optimizations)
- **1:** Normal latency optimizations (~50% of option 3)
- **2:** Strong latency optimizations (~75% of option 3)
- **3:** Max latency optimizations
- **4:** Max latency + text normalizer off (best latency but may mispronounce numbers/dates)
- **Trade-off:** Lower values = less accuracy but faster; higher values = slower but best accuracy
- **Important:** This parameter is deprecated; ElevenLabs recommends other strategies instead

**Recommended Strategies:**
- Use Flash models for low latency
- Leverage streaming endpoints
- Select appropriate voice types

---

## 8. Production Workflow Recommendations

### Audiobook Production Workflow (Multilingual v2)

**Phase 1: Preparation**
1. Clean manuscript: consistent formatting, clear punctuation
2. Identify character names, foreign words, technical terms
3. Create pronunciation dictionary (.PLS file)
4. Select primary narrator voice from Voice Library (test with sample)
5. Test voice_settings with representative sample chapter

**Phase 2: Generation Strategy**

**Option A: Studio (Recommended)**
1. Upload entire manuscript to Studio
2. Assign narrator voice
3. Assign character voices (if using multi-voice)
4. Generate full audiobook
5. Use Studio's waveform editor to identify issues
6. Regenerate only problem segments (surgical edits)
7. Adjust timing between paragraphs/chapters as needed
8. Add music/sound effects on separate tracks (optional)
9. Export final audio

**Option B: API (Programmatic)**
1. Split manuscript into chapters
2. Further split chapters into chunks (~5000-8000 chars for Multilingual v2)
3. Generate chunks with continuity parameters:
   ```python
   for i, chunk in enumerate(chunks):
       previous_text = chunks[i-1][-200:] if i > 0 else None
       next_text = chunks[i+1][:200] if i < len(chunks)-1 else None

       response = generate_speech(
           text=chunk,
           voice_id=narrator_voice_id,
           model_id="eleven_multilingual_v2",
           voice_settings={
               "stability": 65,
               "similarity_boost": 75,
               "style": 0,
               "speed": 1.0
           },
           previous_text=previous_text,
           next_text=next_text,
           pronunciation_dictionary_locators=[{"id": dict_id, "version": dict_version}]
       )

       save_audio(response, f"chapter_{chapter_num}_chunk_{i}.mp3")
   ```
4. Save request IDs for each chunk
5. Listen for issues
6. Regenerate problem chunks with `previous_request_ids` and `next_request_ids`
7. Concatenate audio files in post-production
8. Apply mastering/normalization

**Phase 3: Quality Control**
1. Listen to full audiobook at 1x speed
2. Check for:
   - Mispronunciations
   - Awkward pauses or rushed segments
   - Voice consistency
   - Proper prosody at chunk boundaries
   - Emotional delivery matching content
3. Identify timestamps of issues
4. Regenerate problem segments
5. Re-splice corrected audio

**Phase 4: Finalization**
1. Audio mastering: normalize volume, remove clicks/pops
2. Add chapter markers
3. Export in required format (MP3, M4B, etc.)
4. Quality check on multiple playback devices

---

## Appendix A: API Quick Reference

### Text-to-Speech Endpoint

**POST** `https://api.elevenlabs.io/v1/text-to-speech/{voice_id}`

**Headers:**
```
xi-api-key: YOUR_API_KEY
Content-Type: application/json
```

**Body:**
```json
{
  "text": "Your text here",
  "model_id": "eleven_multilingual_v2",
  "voice_settings": {
    "stability": 0.5,
    "similarity_boost": 0.75,
    "style": 0.0,
    "speed": 1.0,
    "use_speaker_boost": true
  },
  "pronunciation_dictionary_locators": [
    {
      "pronunciation_dictionary_id": "dict_id_here",
      "version_id": "version_id_here"
    }
  ],
  "previous_text": "Optional context from previous chunk",
  "next_text": "Optional context from next chunk",
  "previous_request_ids": ["optional_req_id_1"],
  "next_request_ids": ["optional_req_id_2"],
  "output_format": "mp3_44100_128",
  "seed": 42,
  "apply_text_normalization": "auto",
  "language_code": "en"
}
```

**Response:**
- Audio file (binary)
- Headers include `request-id` (save this for continuity)

---

### Streaming Endpoint

**POST** `https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream`

Same parameters as above, but returns streaming audio chunks for real-time playback.

---

### Key Parameters Summary

| Parameter | Type | Range/Options | Default | Notes |
|-----------|------|---------------|---------|-------|
| `text` | string | Max 10,000 chars (Multilingual v2) | Required | The text to convert |
| `model_id` | string | `eleven_multilingual_v2`, `eleven_flash_v2_5`, etc. | `eleven_multilingual_v2` | Model selection |
| `voice_id` | string | Voice ID from library | Required | Path parameter |
| `stability` | number | 0.0-1.0 | ~0.5 | Voice consistency |
| `similarity_boost` | number | 0.0-1.0 | ~0.75 | Adherence to original voice |
| `style` | number | 0.0-1.0 | 0.0 | Style exaggeration |
| `speed` | number | 0.7-1.2 | 1.0 | Speech rate |
| `use_speaker_boost` | boolean | true/false | true | Enhance similarity (increases latency) |
| `output_format` | string | `mp3_22050_32`, `mp3_44100_128`, `pcm_16000`, etc. | `mp3_44100_128` | Codec and quality |
| `seed` | integer | 0-4294967295 | None | For deterministic sampling (best effort) |
| `previous_text` | string | Text snippet | None | Context from previous chunk |
| `next_text` | string | Text snippet | None | Context from next chunk |
| `previous_request_ids` | array | Max 3 request IDs | None | Audio-level continuity |
| `next_request_ids` | array | Max 3 request IDs | None | Audio-level continuity |
| `apply_text_normalization` | string | `auto`, `on`, `off` | `auto` | Spell out numbers, dates |
| `apply_language_text_normalization` | boolean | true/false | false | Language-specific normalization (increases latency, currently supports Japanese) |
| `language_code` | string | ISO 639-1 code (e.g., `en`, `es`) | None | Enforce language |
| `pronunciation_dictionary_locators` | array | Max 3 dictionaries | None | Custom pronunciation rules |
| `enable_logging` | boolean | true/false | true | Disabling activates zero retention mode (enterprise-only) |

---

## Appendix B: Common Pitfalls and Solutions

| Problem | Cause | Solution |
|---------|-------|----------|
| **Mispronounced names** | Unusual spelling, ambiguous phonetics | Use pronunciation dictionary, phoneme tags (Flash/Turbo v2), or phonetic spelling |
| **Flat, robotic delivery** | Stability too high, lack of emotional context | Lower stability (30-50), add emotional descriptors, use varied punctuation |
| **Voice speeds up mid-generation** | Too many `<break>` tags, instability | Use `<break>` sparingly, increase stability, check text formatting |
| **Awkward pauses between paragraphs** | Natural prosody reset, occasional artifacts | Use paragraph breaks intentionally; if artifacts occur, regenerate preceding paragraph |
| **Inconsistent voice across chunks** | Different voice_settings, no continuity parameters | Use same voice_settings; use `previous_text`/`next_text` or `previous_request_ids`/`next_request_ids` |
| **Numbers pronounced wrong** | Ambiguous digit formatting, normalization off | Write numbers as words, enable text normalization (`apply_text_normalization`) |
| **Acronyms read as words** | Model interprets as word not abbreviation | Space out letters ("N A S A"), use pronunciation dictionary |
| **Voice changes accent mid-narration** | Stability too low, unusual text | Increase stability (60+), ensure consistent formatting, check for trigger words |
| **Dialogue sounds like narration** | Lack of structural differentiation | Use contractions, fragments, emotional tags, punctuation variation |
| **Rushing through long sentences** | Lack of breathing points | Add commas, use `<break>` tags, split into shorter sentences |

---

## Appendix C: Resources and Tools

### Official ElevenLabs Resources

- **Main Documentation:** https://elevenlabs.io/docs/overview/intro
- **API Reference:** https://elevenlabs.io/docs/api-reference/text-to-speech/convert
- **Best Practices:** https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices
- **Models Overview:** https://elevenlabs.io/docs/overview/models
- **Voice Library:** https://elevenlabs.io/voice-library
- **Studio (Projects):** https://elevenlabs.io/projects
- **Help Center:** https://help.elevenlabs.io/hc/en-us

### Pronunciation Tools

- **CMU Pronouncing Dictionary:** http://www.speech.cs.cmu.edu/cgi-bin/cmudict
- **IPA Chart:** https://www.internationalphoneticassociation.org/content/ipa-chart
- **Sequitur G2P:** Grapheme-to-phoneme conversion tool
- **Phonetisaurus:** Phonetic dictionary builder
- **eSpeak:** Text-to-speech with phoneme output

### Third-Party Guides

- **"On Text Markup For the ElevenLabs v3 Text-to-Speech"** by Victor Kh. (Medium)
- **"ElevenLabs Cheat Sheet"** by Webfuse (2025 Guide)
- **"How to Create a Professional & Engaging Audiobook with AI"** by Kristopher Dunham (Medium)

---

## Glossary

**API (Application Programming Interface):** Programmatic interface for generating speech via HTTP requests.

**CMU Arpabet:** Carnegie Mellon University's ASCII phonetic alphabet for English pronunciation.

**Concurrency:** Number of simultaneous API requests allowed (varies by subscription tier).

**Deterministic Sampling:** Using a seed to attempt reproducible output.

**IPA (International Phonetic Alphabet):** Universal phonetic notation system.

**Latency:** Time between request and first audio output (measured in milliseconds).

**Multilingual v2 (eleven_multilingual_v2):** ElevenLabs' primary production model for audiobooks; 29 languages, high emotional range, 10,000 character limit.

**Normalization (Text Normalization):** Automatic conversion of numbers, dates, and symbols into spoken form.

**Phoneme:** Smallest unit of sound in speech; used for pronunciation specification.

**PLS (Pronunciation Lexicon Specification):** XML-based file format for pronunciation dictionaries.

**Prosody:** Patterns of rhythm, stress, and intonation in speech.

**Request ID:** Unique identifier for each API generation; used for audio-level continuity in chunking.

**Seed:** Integer parameter for deterministic generation (best effort, not guaranteed).

**Similarity Boost (use_speaker_boost):** Setting controlling adherence to original voice characteristics.

**SSML (Speech Synthesis Markup Language):** XML-based markup for controlling speech synthesis (limited support in ElevenLabs).

**Stability:** Voice setting controlling consistency vs. emotional variation.

**Streaming:** Real-time audio generation and playback as chunks are produced.

**Studio:** ElevenLabs' timeline-based production environment for long-form audio (formerly Projects).

**Style (Style Exaggeration):** Setting amplifying original speaker's style (increases latency, reduces stability).

**TTS (Text-to-Speech):** Technology converting written text into spoken audio.

**Voice Library:** ElevenLabs' collection of pre-made and user-generated voices.

---

## Final Notes

This reference document is based on comprehensive research of ElevenLabs documentation, official guides, community resources, and developer forums as of February 2026.

**For Audiobook Narration:**
- **Primary Model:** `eleven_multilingual_v2`
- **Primary Tool:** ElevenLabs Studio (for ease) or API (for automation)
- **Primary Settings:** Stability 50-70, Similarity 75, Style 0, Speed 1.0
- **Key Techniques:**
  - Use pronunciation dictionaries for character names
  - Chunk intelligently with continuity parameters
  - Vary stability for narration (high) vs. dialogue (lower)
  - Use punctuation strategically for pacing
  - Provide emotional context in text
  - Test extensively before full production

**Remember:**
- ElevenLabs models are non-deterministic; expect variation
- Quality storytelling relies on text structure as much as voice settings
- Studio's surgical regeneration saves time and cost
- Continuity parameters are essential for long-form chunked content

**Experiment and Iterate:**
Every voice, every story, and every narrator has unique needs. Use this guide as a foundation, but test extensively with your specific content to find optimal settings.

---

## Sources

This document was compiled from the following sources:

- [Create speech | ElevenLabs Documentation](https://elevenlabs.io/docs/api-reference/text-to-speech/convert)
- [Models | ElevenLabs Documentation](https://elevenlabs.io/docs/overview/models)
- [Best practices | ElevenLabs Documentation](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices)
- [Do pauses and SSML phoneme tags work with the API? – ElevenLabs](https://help.elevenlabs.io/hc/en-us/articles/24352686926609-Do-pauses-and-SSML-phoneme-tags-work-with-the-API)
- [Stitching multiple requests | ElevenLabs Documentation](https://elevenlabs.io/docs/eleven-api/guides/cookbooks/text-to-speech/request-stitching)
- [Voice Settings - ElevenLabs](https://elevenlabs-sdk.mintlify.app/speech-synthesis/voice-settings)
- [Using pronunciation dictionaries | ElevenLabs Documentation](https://elevenlabs.io/docs/eleven-api/guides/cookbooks/text-to-speech/pronunciation-dictionaries)
- [ElevenLabs Agents voice design guide | ElevenLabs Documentation](https://elevenlabs.io/docs/agents-platform/customization/voice/best-practices/conversational-voice-design)
- [Studio overview | ElevenLabs Documentation](https://elevenlabs.io/docs/creative-platform/products/studio)
- [Latency optimization | ElevenLabs Documentation](https://elevenlabs.io/docs/developers/best-practices/latency-optimization)
- [What audio formats do you support? – ElevenLabs](https://help.elevenlabs.io/hc/en-us/articles/15754340124305-What-audio-formats-do-you-support)
- [Troubleshooting | ElevenLabs Documentation](https://elevenlabs.io/docs/creative-platform/troubleshooting)
- [How to make an audiobook using AI in 2026 our ultimate guide](https://elevenlabs.io/blog/how-to-make-an-audiobook)
- [ElevenLabs Audio Tags: More control over AI Voices](https://elevenlabs.io/blog/v3-audiotags)
- [Why are numbers, dates, symbols and acronyms not properly pronounced or spoken in the correct language? – ElevenLabs](https://help.elevenlabs.io/hc/en-us/articles/14888917355409)
- [Introducing Turbo v2.5, low latency text to speech in 32 languages](https://elevenlabs.io/blog/introducing-turbo-v25)
- [Medium: "On Text Markup For the ElevenLabs v3 Text-to-Speech" by Victor Kh.](https://medium.com/@v-jur-kh/on-text-markup-for-the-elevenlabs-v3-text-to-speech-2b0a330110e1)
- [Webfuse: "ElevenLabs Cheat Sheet: Complete Guide to TTS" (2025)](https://www.webfuse.com/elevenlabs-cheat-sheet)
- [Medium: "How to Create a Professional & Engaging Audiobook with AI" by Kristopher Dunham](https://medium.com/@creativeaininja/how-to-create-a-professional-engaging-audiobook-with-ai-302664297e46)
- [Audio Generation Plugin: "ElevenLabs Eleven v3 Alpha - Complete Guide to Audio Tags"](https://audio-generation-plugin.com/elevenlabs-v3/)
- [Turn any long-form content into audio with Studio.](https://elevenlabs.io/blog/narrate-any-project)
- [How can I add pauses? – ElevenLabs](https://help.elevenlabs.io/hc/en-us/articles/13416374683665-How-can-I-add-pauses)
- [Why is my voice mispronouncing certain words? – ElevenLabs](https://help.elevenlabs.io/hc/en-us/articles/19448694780177-Why-is-my-voice-mispronouncing-certain-words)
- [Eleven v3 Audio Tags: Multi-Character Dialogue in AI Speech](https://elevenlabs.io/blog/eleven-v3-audio-tags-bringing-multi-character-dialogue-to-life)
- [What models do you offer and what is the difference between them? – ElevenLabs](https://help.elevenlabs.io/hc/en-us/articles/17883183930129-What-models-do-you-offer-and-what-is-the-difference-between-them)
- [Can I reduce API latency? – ElevenLabs](https://help.elevenlabs.io/hc/en-us/articles/15726761640721-Can-I-reduce-API-latency)

---

**End of Reference Document**
