#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
"""Generate SRT subtitles from the audiobook narration.

1. Transcribe story3_narration.mp3 via ElevenLabs Scribe (word timestamps)
2. Save raw transcription to story3_stt.json for reuse
3. Align per-chapter against original text (story3_clean.txt)
4. Replace transcribed text with original, keeping timestamps
5. Group into subtitle cues and write SRT

Usage:
  uv run generate_subtitles.py
"""

import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from elevenlabs import ElevenLabs

API_KEY = os.environ.get("ELEVEN_LABS_API_KEY", "")

AUDIO_FILE = Path("/Users/dotto/Projects/english/story3_narration.mp3")
M4B_FILE = Path("/Users/dotto/Projects/english/story3_narration.m4b")
ORIGINAL_TEXT = Path("/Users/dotto/Projects/english/story3_clean.txt")
OUTPUT_SRT = Path("/Users/dotto/Projects/english/story3_subtitles.srt")
STT_CACHE = Path("/Users/dotto/Projects/english/story3_stt.json")

MAX_CUE_CHARS = 80
MAX_CUE_WORDS = 12
MAX_CUE_SECS = 7.0


# ── Transcription ───────────────────────────────────────────────────────────

def transcribe(client: ElevenLabs, audio_path: Path) -> list[dict]:
    """Transcribe audio via ElevenLabs Scribe, return word-level timestamps."""
    # Check cache first
    if STT_CACHE.exists():
        print(f"Loading cached transcription from {STT_CACHE.name}...")
        data = json.loads(STT_CACHE.read_text())
        print(f"  Loaded: {len(data)} words")
        return data

    size_mb = audio_path.stat().st_size / (1024 * 1024)
    print(f"Transcribing {audio_path.name} ({size_mb:.0f} MB) via ElevenLabs Scribe...")
    print("  (this may take a few minutes for a 60-minute file)", flush=True)

    with open(audio_path, "rb") as f:
        result = client.speech_to_text.convert(
            file=f,
            model_id="scribe_v1",
            language_code="eng",
            timestamps_granularity="word",
        )

    words = []
    if hasattr(result, "words") and result.words:
        for w in result.words:
            words.append({
                "text": w.text.strip() if hasattr(w, "text") else str(w),
                "start": float(w.start) if hasattr(w, "start") else 0.0,
                "end": float(w.end) if hasattr(w, "end") else 0.0,
            })

    print(f"  Transcribed: {len(words)} words")
    if words:
        dur = words[-1]["end"]
        print(f"  Duration: {dur / 60:.0f}m{dur % 60:.0f}s")

    # Cache for reuse
    STT_CACHE.write_text(json.dumps(words))
    print(f"  Cached to {STT_CACHE.name}")

    return words


# ── Chapter extraction ──────────────────────────────────────────────────────

def get_chapters() -> list[dict]:
    """Read chapter markers from M4B via ffprobe."""
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_chapters", str(M4B_FILE)],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(result.stdout)
    chapters = []
    for ch in data["chapters"]:
        chapters.append({
            "title": ch["tags"]["title"],
            "start": float(ch["start_time"]),
            "end": float(ch["end_time"]),
        })
    return chapters


def split_original_by_parts(text: str) -> list[tuple[str, str, int]]:
    """Split original text into (part_label, text, header_word_count) tuples."""
    parts = []
    sections = re.split(r"\n\n+", text.strip())

    current_label = "Title"
    current_text = []
    header_words = 0

    for section in sections:
        section = section.strip()
        if not section:
            continue
        match = re.match(r"^Part\s+([IVXLC]+):\s*(.*)", section)
        if match:
            if current_text:
                parts.append((current_label, " ".join(current_text), header_words))
            current_label = f"Part {match.group(1)}"
            header_text = section
            header_words = len(header_text.split())
            current_text = [header_text]
        else:
            if not current_text:
                header_words = len(section.split())
            current_text.append(section)

    if current_text:
        parts.append((current_label, " ".join(current_text), header_words))

    return parts


# ── Text alignment ──────────────────────────────────────────────────────────

def normalize(w: str) -> str:
    """Normalize a word for fuzzy comparison."""
    # Lowercase, strip punctuation except apostrophes
    return re.sub(r"[^\w']", "", w.lower().replace("\u2019", "'"))


def attach_emdashes(tokens: list[str]) -> list[str]:
    """Attach standalone em/en-dashes to the preceding word."""
    result = []
    for token in tokens:
        if token in ("\u2014", "\u2013", "--") and result:
            result[-1] += " " + token
        else:
            result.append(token)
    return result


def align_chapter(stt_words: list[dict], orig_text: str) -> list[dict]:
    """Align STT words with original text for one chapter."""
    orig_tokens = attach_emdashes(orig_text.split())
    if not stt_words or not orig_tokens:
        return []

    stt_norm = [normalize(w["text"]) for w in stt_words]
    orig_norm = [normalize(w) for w in orig_tokens]

    # Filter out empty normalized tokens from STT
    stt_filtered = [(i, n) for i, n in enumerate(stt_norm) if n]
    stt_indices = [i for i, _ in stt_filtered]
    stt_norm_filtered = [n for _, n in stt_filtered]

    orig_filtered = [(i, n) for i, n in enumerate(orig_norm) if n]
    orig_indices = [i for i, _ in orig_filtered]
    orig_norm_filtered = [n for _, n in orig_filtered]

    matcher = difflib.SequenceMatcher(
        None, stt_norm_filtered, orig_norm_filtered, autojunk=False
    )

    corrected: list[dict] = []
    mismatches = 0

    for op, s1, s2, o1, o2 in matcher.get_opcodes():
        if op == "equal":
            for si_idx, oi_idx in zip(range(s1, s2), range(o1, o2)):
                si = stt_indices[si_idx]
                oi = orig_indices[oi_idx]
                corrected.append({
                    "text": orig_tokens[oi],
                    "start": stt_words[si]["start"],
                    "end": stt_words[si]["end"],
                })
        elif op == "replace":
            mismatches += (o2 - o1)
            # Map original words to STT time span proportionally
            si_start = stt_indices[s1]
            si_end = stt_indices[s2 - 1]
            t_start = stt_words[si_start]["start"]
            t_end = stt_words[si_end]["end"]
            span = max(t_end - t_start, 0.01)
            n = o2 - o1
            for j in range(n):
                oi = orig_indices[o1 + j]
                corrected.append({
                    "text": orig_tokens[oi],
                    "start": t_start + span * (j / n),
                    "end": t_start + span * ((j + 1) / n),
                })
        elif op == "insert":
            mismatches += (o2 - o1)
            # Original words not in STT — interpolate from neighbors
            if corrected:
                t_base = corrected[-1]["end"]
            elif s1 < len(stt_indices):
                t_base = stt_words[stt_indices[s1]]["start"]
            else:
                t_base = 0.0
            # Estimate ~0.3s per word (typical speaking rate)
            for j in range(o2 - o1):
                oi = orig_indices[o1 + j]
                corrected.append({
                    "text": orig_tokens[oi],
                    "start": t_base + j * 0.3,
                    "end": t_base + (j + 1) * 0.3,
                })
        # "delete": STT words not in original — skip

    return corrected, mismatches


def align_all(stt_words: list[dict], chapters: list[dict],
              original_text: str) -> list[dict]:
    """Align STT words against original text, chapter by chapter."""
    orig_parts = split_original_by_parts(original_text)

    # Match chapters to original parts by position
    # chapters: [Title, Part I, Part II, ..., Part X] (11 items)
    # orig_parts: [(Title, text), (Part I, text), ...] (11 items)

    all_corrected: list[dict] = []
    total_mismatches = 0
    total_words = 0

    for i, (chapter, orig_part) in enumerate(zip(chapters, orig_parts)):
        ch_start = chapter["start"]
        ch_end = chapter["end"]
        label = chapter["title"]
        orig_label, orig_text, header_words = orig_part

        # Filter STT words in this chapter's time range
        ch_stt = [w for w in stt_words
                  if w["start"] >= ch_start - 0.5 and w["start"] < ch_end + 0.5]

        print(f"  {label:40s}  STT:{len(ch_stt):5d}  "
              f"Orig:{len(orig_text.split()):5d}", end="", flush=True)

        corrected, mismatches = align_chapter(ch_stt, orig_text)

        # Mark chapter boundaries for cue grouping
        if corrected:
            corrected[0]["force_break"] = True
            if header_words < len(corrected):
                corrected[header_words]["force_break"] = True

        all_corrected.extend(corrected)
        total_mismatches += mismatches
        total_words += len(orig_text.split())

        pct = mismatches / max(len(orig_text.split()), 1) * 100
        print(f"  → {len(corrected):5d} words ({pct:.0f}% corrected)")

    print(f"\n  Total: {len(all_corrected)} words, "
          f"{total_mismatches} corrected ({total_mismatches / max(total_words, 1) * 100:.1f}%)")

    return all_corrected


# ── SRT generation ──────────────────────────────────────────────────────────

def format_ts(seconds: float) -> str:
    """Format seconds as SRT timestamp HH:MM:SS,mmm."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def group_into_cues(words: list[dict]) -> list[list[dict]]:
    """Group words into subtitle cues with sensible line lengths."""
    cues: list[list[dict]] = []
    current: list[dict] = []
    current_chars = 0

    for w in words:
        text = w["text"]

        should_break = False
        if current:
            if w.get("force_break"):
                should_break = True
            else:
                added = len(text) + 1
                duration = w["start"] - current[0]["start"]
                if current_chars + added > MAX_CUE_CHARS:
                    should_break = True
                elif len(current) + 1 > MAX_CUE_WORDS:
                    should_break = True
                elif duration > MAX_CUE_SECS:
                    should_break = True
                elif (current_chars > MAX_CUE_CHARS * 0.4
                      and current[-1]["text"].rstrip()[-1:] in ".!?\""):
                    should_break = True

        if should_break:
            cues.append(current)
            current = []
            current_chars = 0

        current.append(w)
        current_chars += len(text) + (1 if len(current) > 1 else 0)

    if current:
        cues.append(current)

    return cues


def write_srt(cues: list[list[dict]], path: Path):
    """Write subtitle cues to SRT file."""
    lines: list[str] = []

    for i, cue in enumerate(cues, 1):
        start = format_ts(cue[0]["start"])
        end = format_ts(cue[-1]["end"])
        text = " ".join(w["text"] for w in cue)

        # Split long lines roughly in half at a space
        if len(text) > 42:
            mid = len(text) // 2
            left = text.rfind(" ", 0, mid + 10)
            right = text.find(" ", max(0, mid - 10))
            if left > 0 and (right < 0 or (mid - left) <= (right - mid)):
                split = left
            elif right > 0:
                split = right
            else:
                split = -1
            if split > 0:
                text = text[:split] + "\n" + text[split + 1:]

        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    if not API_KEY:
        print("Error: ELEVEN_LABS_API_KEY not set")
        sys.exit(1)

    if not AUDIO_FILE.exists():
        print(f"Error: audio not found: {AUDIO_FILE}")
        sys.exit(1)

    if OUTPUT_SRT.exists():
        print(f"SRT already exists: {OUTPUT_SRT}")
        print("Delete to regenerate.")
        sys.exit(0)

    client = ElevenLabs(api_key=API_KEY)

    # 1. Transcribe (or load from cache)
    stt_words = transcribe(client, AUDIO_FILE)
    if not stt_words:
        print("Error: transcription returned no words")
        sys.exit(1)

    # 2. Get chapters
    chapters = get_chapters()
    print(f"\nChapters: {len(chapters)}")

    # 3. Align per-chapter with original text
    print("Aligning per-chapter with original text...\n")
    original = ORIGINAL_TEXT.read_text()
    corrected = align_all(stt_words, chapters, original)

    # 4. Group into cues
    cues = group_into_cues(corrected)

    # 5. Fix overlaps (clamp end time to next cue's start)
    fixed = 0
    for i in range(len(cues) - 1):
        cur_end = cues[i][-1]["end"]
        nxt_start = cues[i + 1][0]["start"]
        if cur_end > nxt_start:
            cues[i][-1] = {**cues[i][-1], "end": nxt_start - 0.05}
            fixed += 1
    if fixed:
        print(f"\n  Fixed {fixed} overlapping cue(s)")

    print(f"\n  Cues: {len(cues)}")

    # 5. Write SRT
    write_srt(cues, OUTPUT_SRT)
    duration = corrected[-1]["end"] if corrected else 0
    size_kb = OUTPUT_SRT.stat().st_size / 1024
    print(f"\n✓ {OUTPUT_SRT.name} ({len(cues)} cues, "
          f"{duration / 60:.0f}m{duration % 60:.0f}s, {size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
