#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
"""Narrate an annotated story using ElevenLabs TTS API.

Annotation format supported in the input file:

  %% VOICE: stability=0.48, similarity_boost=0.75, style=0.30, speed=0.92
    Sets voice parameters for all subsequent text until the next directive.
    Any subset of parameters can be specified; unmentioned ones keep their value.

  <break time="2.0s" />
    Inserts a pause of up to 3.0 seconds. Processed natively by the
    eleven_multilingual_v2 model — these tags are sent as-is in the API text.

  %% NOTE: any human-readable comment
    Stripped before sending to TTS.

Usage:
  uv run narrate_story3.py              # dry-run — shows chunk plan and quota
  uv run narrate_story3.py --confirm    # generates audio and concatenates

Features:
  - Per-section voice settings via %% VOICE directives
  - Cross-chunk prosody continuity (previous_text / next_text)
  - Resumable: skips already-generated chunk files
  - Pre-flight quota check with confirmation gate
  - Final concatenation via ffmpeg
"""

import base64
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from elevenlabs import ElevenLabs
from elevenlabs.types import VoiceSettings as ELVoiceSettings

# ─── Configuration ───────────────────────────────────────────────────────────

VOICE_ID = "lfBVYbXnblkOddWFfEIg"
API_KEY = os.environ.get("ELEVEN_LABS_API_KEY", "")
MODEL_ID = "eleven_multilingual_v2"
OUTPUT_FORMAT = "mp3_44100_128"

INPUT_FILE = Path("/Users/dotto/Projects/english/story3_narrated.txt")
OUTPUT_FILE = Path("/Users/dotto/Projects/english/story3_narration.mp3")
OUTPUT_SRT = Path("/Users/dotto/Projects/english/story3_subtitles.srt")
CHUNK_DIR = Path("/Users/dotto/Projects/english/narration_chunks_s3")

MAX_CHARS = 4500   # Per-chunk limit (model max 10,000; stay well under)
CONTEXT_CHARS = 500  # Chars of surrounding text for prosody continuity


# ─── Voice settings ──────────────────────────────────────────────────────────

@dataclass
class VoiceSettings:
    """Parameters controlling voice behaviour for a chunk of text.

    stability:        0.0–1.0  Lower = wider emotional range; higher = steadier.
    similarity_boost: 0.0–1.0  Fidelity to the original voice sample.
    style:            0.0–1.0  Amplifies the voice's natural style characteristics.
    speed:            0.7–1.2  Playback speed (1.0 = normal).
    """
    stability: float = 0.48
    similarity_boost: float = 0.75
    style: float = 0.30
    speed: float = 0.92

    def api_voice_settings(self) -> ELVoiceSettings:
        """Return the ElevenLabs VoiceSettings object for the API."""
        return ELVoiceSettings(
            stability=self.stability,
            similarity_boost=self.similarity_boost,
            style=self.style,
            speed=self.speed,
        )

    def clone(self) -> "VoiceSettings":
        return VoiceSettings(
            stability=self.stability,
            similarity_boost=self.similarity_boost,
            style=self.style,
            speed=self.speed,
        )

    def short(self) -> str:
        return (f"stab={self.stability:.2f} sim={self.similarity_boost:.2f} "
                f"style={self.style:.2f} spd={self.speed:.2f}")


# ─── Chunk ───────────────────────────────────────────────────────────────────

@dataclass
class Chunk:
    index: int
    text: str           # TTS text (may include <break> tags)
    voice: VoiceSettings
    section: str = ""   # Human label from %% NOTE


# ─── Parsing ─────────────────────────────────────────────────────────────────

def parse_annotated_file(raw: str) -> list[Chunk]:
    """Parse an annotated narration file into TTS-ready Chunks.

    1. Extract %% VOICE directives to set per-section voice settings.
    2. Strip %% NOTE comments.
    3. Split remaining text at paragraph boundaries into chunks ≤ MAX_CHARS.
    4. Assign voice settings to each chunk based on the most recent directive.
    """
    current_voice = VoiceSettings()
    current_note = ""
    segments: list[tuple[str, VoiceSettings, str]] = []  # (text, voice, note)
    buf: list[str] = []

    for line in raw.splitlines():
        stripped = line.strip()

        if stripped.startswith("%% VOICE:"):
            # Flush buffer
            if buf:
                segments.append(("\n".join(buf), current_voice.clone(), current_note))
                buf = []
            # Parse key=value pairs
            for item in stripped.split(":", 1)[1].split(","):
                item = item.strip()
                if "=" in item:
                    k, v = item.split("=", 1)
                    k = k.strip()
                    if hasattr(current_voice, k):
                        setattr(current_voice, k, float(v.strip()))

        elif stripped.startswith("%% NOTE:"):
            current_note = stripped.split(":", 1)[1].strip()

        elif stripped.startswith("%%"):
            continue  # Other directives — skip

        else:
            buf.append(line)

    if buf:
        segments.append(("\n".join(buf), current_voice.clone(), current_note))

    # Split each segment into chunks at paragraph boundaries
    chunks: list[Chunk] = []
    idx = 0
    for seg_text, voice, note in segments:
        for piece in _split_at_paragraphs(seg_text, MAX_CHARS):
            chunks.append(Chunk(index=idx, text=piece, voice=voice, section=note))
            idx += 1

    return chunks


def _split_at_paragraphs(text: str, max_chars: int) -> list[str]:
    """Split text into chunks at double-newline paragraph boundaries."""
    paragraphs = text.split("\n\n")
    result: list[str] = []
    current = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        candidate = (current + "\n\n" + para).strip() if current else para
        if len(candidate) > max_chars and current:
            result.append(current)
            current = para
        else:
            current = candidate

    if current.strip():
        result.append(current.strip())

    return result


# ─── TTS helpers ─────────────────────────────────────────────────────────────

def get_quota(client: ElevenLabs) -> tuple[int, int, int]:
    """Return (used, limit, remaining) character counts."""
    sub = client.user.subscription.get()
    used = sub.character_count
    limit = sub.character_limit
    return used, limit, limit - used


def chunk_mp3_path(index: int) -> Path:
    return CHUNK_DIR / f"chunk_{index:03d}.mp3"


def chunk_json_path(index: int) -> Path:
    return CHUNK_DIR / f"chunk_{index:03d}.json"


# ─── SRT generation ──────────────────────────────────────────────────────────

MAX_CUE_CHARS = 80
MAX_CUE_WORDS = 12
MAX_CUE_SECS = 7.0


def chars_to_words(alignment: dict, offset: float) -> list[dict]:
    """Extract word-level timestamps from character-level alignment."""
    chars = alignment["characters"]
    starts = alignment["character_start_times_seconds"]
    ends = alignment["character_end_times_seconds"]

    words = []
    buf = []
    word_start_idx = None

    for i, ch in enumerate(chars):
        if ch.isspace():
            if buf:
                text = "".join(buf)
                if not text.startswith("<"):  # skip SSML fragments
                    words.append({
                        "text": text,
                        "start": starts[word_start_idx] + offset,
                        "end": ends[i - 1] + offset,
                    })
                buf = []
                word_start_idx = None
        else:
            buf.append(ch)
            if word_start_idx is None:
                word_start_idx = i

    if buf:
        text = "".join(buf)
        if not text.startswith("<"):
            words.append({
                "text": text,
                "start": starts[word_start_idx] + offset,
                "end": ends[-1] + offset,
            })

    # Attach standalone em-dashes to preceding word
    merged = []
    for w in words:
        if w["text"] in ("\u2014", "\u2013", "--") and merged:
            merged[-1]["text"] += " " + w["text"]
            merged[-1]["end"] = w["end"]
        else:
            merged.append(w)

    return merged


def format_srt_ts(seconds: float) -> str:
    """Format seconds as SRT timestamp HH:MM:SS,mmm."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def generate_srt(chunks: list, durations: list[float], output_path: Path):
    """Generate SRT subtitles from per-chunk character alignment JSONs."""
    all_words = []
    offset = 0.0

    for c, dur in zip(chunks, durations):
        jp = chunk_json_path(c.index)
        if jp.exists():
            alignment = json.loads(jp.read_text())
            all_words.extend(chars_to_words(alignment, offset))
        offset += dur

    if not all_words:
        print("  No alignment data — skipping SRT generation")
        return

    # Group into cues
    cues: list[list[dict]] = []
    current: list[dict] = []
    current_chars = 0

    for w in all_words:
        text = w["text"]
        should_break = False
        if current:
            added = len(text) + 1
            duration = w["start"] - current[0]["start"]
            if current_chars + added > MAX_CUE_CHARS:
                should_break = True
            elif len(current) + 1 > MAX_CUE_WORDS:
                should_break = True
            elif duration > MAX_CUE_SECS:
                should_break = True
            elif (current_chars > MAX_CUE_CHARS * 0.4
                  and current[-1]["text"].rstrip()[-1:] in '.!?"'):
                should_break = True

        if should_break:
            cues.append(current)
            current = []
            current_chars = 0

        current.append(w)
        current_chars += len(text) + (1 if len(current) > 1 else 0)

    if current:
        cues.append(current)

    # Fix overlaps
    for i in range(len(cues) - 1):
        if cues[i][-1]["end"] > cues[i + 1][0]["start"]:
            cues[i][-1] = {**cues[i][-1],
                           "end": cues[i + 1][0]["start"] - 0.05}

    # Write SRT
    lines: list[str] = []
    for i, cue in enumerate(cues, 1):
        start = format_srt_ts(cue[0]["start"])
        end = format_srt_ts(cue[-1]["end"])
        text = " ".join(w["text"] for w in cue)
        if len(text) > 42:
            mid = len(text) // 2
            left = text.rfind(" ", 0, mid + 10)
            right = text.find(" ", max(0, mid - 10))
            if left > 0 and (right < 0 or (mid - left) <= (right - mid)):
                split_at = left
            elif right > 0:
                split_at = right
            else:
                split_at = -1
            if split_at > 0:
                text = text[:split_at] + "\n" + text[split_at + 1:]
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  ✓ {output_path.name} ({len(cues)} cues)")


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    if not API_KEY:
        print("Error: ELEVEN_LABS_API_KEY not set")
        sys.exit(1)

    confirmed = "--confirm" in sys.argv

    # ── Parse and plan ──
    raw = INPUT_FILE.read_text()
    chunks = parse_annotated_file(raw)

    total_chars = sum(len(c.text) for c in chunks)
    print(f"Story: {total_chars:,} chars across {len(chunks)} chunks")
    print(f"Input: {INPUT_FILE}")
    print(f"Output: {OUTPUT_FILE}\n")

    # ── Identify pending / existing chunks ──
    CHUNK_DIR.mkdir(exist_ok=True)
    pending: list[int] = []
    existing: list[int] = []

    for c in chunks:
        mp3 = chunk_mp3_path(c.index)
        done = mp3.exists() and mp3.stat().st_size > 1000
        (existing if done else pending).append(c.index)
        status = "DONE" if done else "pending"
        label = f"  [{c.section}]" if c.section else ""
        print(f"  Chunk {c.index + 1:2d}: {len(c.text):>5,} chars  "
              f"{c.voice.short()}  [{status}]{label}")

    chars_needed = sum(len(chunks[i].text) for i in pending)

    if not pending:
        print("\nAll chunks already narrated. Concatenating...")
    else:
        # ── Quota pre-flight ──
        client = ElevenLabs(api_key=API_KEY)
        used, limit, remaining = get_quota(client)

        print(f"\n--- ElevenLabs Quota ---")
        print(f"  Used:      {used:,} / {limit:,}")
        print(f"  Remaining: {remaining:,}")
        print(f"  Required:  {chars_needed:,} ({len(pending)} chunks)")

        if chars_needed > remaining:
            shortfall = chars_needed - remaining
            print(f"\n  INSUFFICIENT CREDITS: need {chars_needed:,} "
                  f"but only {remaining:,} available (shortfall: {shortfall:,}).")
            sys.exit(1)

        # ── Confirmation gate ──
        if not confirmed:
            pct = chars_needed / remaining * 100 if remaining else 0
            after = remaining - chars_needed
            print(f"\nCONFIRM_REQUIRED: This will consume {chars_needed:,} of "
                  f"{remaining:,} remaining credits ({pct:.0f}% of quota).")
            print(f"  Re-run with --confirm to proceed.")
            print(f"\nAGENT_INSTRUCTION: Ask the user to confirm spending "
                  f"{chars_needed:,} ElevenLabs credits ({after:,} remaining after). "
                  f"Then re-run with --confirm.")
            sys.exit(2)

        # ── Generate audio ──
        print(f"\nNarrating {len(pending)} chunks ({chars_needed:,} chars)...\n")

        for i in pending:
            c = chunks[i]
            mp3 = chunk_mp3_path(c.index)

            # Cross-chunk prosody continuity
            prev_text = chunks[i - 1].text[-CONTEXT_CHARS:] if i > 0 else None
            next_text = (chunks[i + 1].text[:CONTEXT_CHARS]
                         if i < len(chunks) - 1 else None)

            label = f" ({c.section})" if c.section else ""
            print(f"  Chunk {i + 1}/{len(chunks)} — "
                  f"{len(c.text):,} chars, speed={c.voice.speed}{label}",
                  flush=True)

            kwargs: dict = dict(
                voice_id=VOICE_ID,
                text=c.text,
                model_id=MODEL_ID,
                output_format=OUTPUT_FORMAT,
                voice_settings=c.voice.api_voice_settings(),
            )

            # Surrounding context for smoother prosody at chunk boundaries
            if prev_text:
                kwargs["previous_text"] = prev_text
            if next_text:
                kwargs["next_text"] = next_text

            result = client.text_to_speech.convert_with_timestamps(**kwargs)
            audio_data = base64.b64decode(result.audio_base64)
            mp3.write_bytes(audio_data)

            # Save character-level timestamps for SRT generation
            if hasattr(result, "alignment") and result.alignment:
                alignment_data = {
                    "characters": list(result.alignment.characters),
                    "character_start_times_seconds": list(
                        result.alignment.character_start_times_seconds),
                    "character_end_times_seconds": list(
                        result.alignment.character_end_times_seconds),
                }
                chunk_json_path(c.index).write_text(json.dumps(alignment_data))

            print(f"    ✓ {len(audio_data):,} bytes")

    # ── Concatenate with chapter markers ──
    all_mp3s = [chunk_mp3_path(i) for i in range(len(chunks))]
    missing = [p for p in all_mp3s if not p.exists()]
    if missing:
        print(f"\nError: missing chunk files: {[str(p) for p in missing]}")
        sys.exit(1)

    # Get duration of each chunk via ffprobe
    print("\nReading chunk durations...")
    durations: list[float] = []
    for mp3 in all_mp3s:
        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", str(mp3)],
            capture_output=True, text=True, check=True,
        )
        info = json.loads(result.stdout)
        dur = float(info["format"]["duration"])
        durations.append(dur)

    # Build chapters by grouping consecutive chunks with the same section label
    chapters: list[tuple[str, float, float]] = []  # (title, start_ms, end_ms)
    cursor_ms = 0.0
    prev_section = None
    chapter_start = 0.0

    for c, dur in zip(chunks, durations):
        section = c.section or f"Chunk {c.index + 1}"
        dur_ms = dur * 1000.0
        if section != prev_section:
            if prev_section is not None:
                chapters.append((prev_section, chapter_start, cursor_ms))
            chapter_start = cursor_ms
            prev_section = section
        cursor_ms += dur_ms

    if prev_section is not None:
        chapters.append((prev_section, chapter_start, cursor_ms))

    # Write ffmetadata file
    metadata_file = CHUNK_DIR / "ffmetadata.txt"
    meta_lines = [";FFMETADATA1", f"title=The Salon on the Rue Saint-Honore", ""]
    for title, start_ms, end_ms in chapters:
        meta_lines.append("[CHAPTER]")
        meta_lines.append("TIMEBASE=1/1000")
        meta_lines.append(f"START={int(start_ms)}")
        meta_lines.append(f"END={int(end_ms)}")
        meta_lines.append(f"title={title}")
        meta_lines.append("")
    metadata_file.write_text("\n".join(meta_lines))

    print(f"\nChapters ({len(chapters)}):")
    for title, start_ms, end_ms in chapters:
        s = int(start_ms / 1000)
        print(f"  {s // 60:02d}:{s % 60:02d}  {title}")

    # Concatenate then mux with chapter metadata
    filelist = CHUNK_DIR / "filelist.txt"
    filelist.write_text("".join(f"file '{p}'\n" for p in all_mp3s))

    concat_tmp = CHUNK_DIR / "concat_tmp.mp3"
    print(f"\nConcatenating {len(all_mp3s)} audio files...")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", str(filelist), "-c", "copy", str(concat_tmp)],
        capture_output=True, check=True,
    )

    print("Embedding chapter markers...")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(concat_tmp), "-i", str(metadata_file),
         "-map_metadata", "1", "-c", "copy", str(OUTPUT_FILE)],
        capture_output=True, check=True,
    )
    concat_tmp.unlink()

    size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)
    print(f"\nOutput: {OUTPUT_FILE} ({size_mb:.1f} MB)")

    # ── Generate SRT subtitles ──
    has_alignments = all(chunk_json_path(i).exists() for i in range(len(chunks)))
    if has_alignments:
        print("\nGenerating SRT subtitles...")
        generate_srt(chunks, durations, OUTPUT_SRT)
    else:
        missing = sum(1 for i in range(len(chunks))
                      if not chunk_json_path(i).exists())
        print(f"\nSRT: {missing} chunks lack alignment data — "
              f"use generate_subtitles.py for STT-based subtitles")

    print("Done!")


if __name__ == "__main__":
    main()
