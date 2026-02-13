#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
"""Narrate a story using ElevenLabs TTS API.

Supports both annotated files (with %% VOICE directives and <break> tags)
and plain clean text files. Annotated files are preferred when present.

Annotation format:
  %% VOICE: stability=0.48, similarity_boost=0.75, style=0.30, speed=0.92
  <break time="2.0s" />
  %% NOTE: any human-readable comment

Usage:
  uv run narrate.py stories/salon              # dry-run
  uv run narrate.py stories/salon --confirm    # generate audio

Features:
  - Per-section voice settings via %% VOICE directives
  - Cross-chunk prosody continuity (previous_text / next_text)
  - Resumable: skips already-generated chunk files
  - Pre-flight quota check with confirmation gate
  - Final concatenation with chapter markers via ffmpeg
  - SRT generation from character-level alignment data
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

API_KEY = os.environ.get("ELEVEN_LABS_API_KEY", "")
MODEL_ID = "eleven_multilingual_v2"
OUTPUT_FORMAT = "mp3_44100_128"

MAX_CHARS = 4500
CONTEXT_CHARS = 500


# ─── Voice settings ──────────────────────────────────────────────────────────

@dataclass
class VoiceSettings:
    stability: float = 0.48
    similarity_boost: float = 0.75
    style: float = 0.30
    speed: float = 0.92

    def api_voice_settings(self) -> ELVoiceSettings:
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


@dataclass
class Chunk:
    index: int
    text: str
    voice: VoiceSettings
    section: str = ""


# ─── Parsing ─────────────────────────────────────────────────────────────────

def parse_annotated_file(raw: str) -> list[Chunk]:
    """Parse an annotated narration file into TTS-ready Chunks."""
    current_voice = VoiceSettings()
    current_note = ""
    segments: list[tuple[str, VoiceSettings, str]] = []
    buf: list[str] = []

    for line in raw.splitlines():
        stripped = line.strip()

        if stripped.startswith("%% VOICE:"):
            if buf:
                segments.append(("\n".join(buf), current_voice.clone(), current_note))
                buf = []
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
            continue

        else:
            buf.append(line)

    if buf:
        segments.append(("\n".join(buf), current_voice.clone(), current_note))

    chunks: list[Chunk] = []
    idx = 0
    for seg_text, voice, note in segments:
        for piece in _split_at_paragraphs(seg_text, MAX_CHARS):
            chunks.append(Chunk(index=idx, text=piece, voice=voice, section=note))
            idx += 1

    return chunks


def parse_plain_file(raw: str) -> list[Chunk]:
    """Parse a plain clean text file into TTS-ready Chunks."""
    voice = VoiceSettings()
    chunks: list[Chunk] = []
    idx = 0
    for piece in _split_at_paragraphs(raw, MAX_CHARS):
        chunks.append(Chunk(index=idx, text=piece, voice=voice))
        idx += 1
    return chunks


def _split_at_paragraphs(text: str, max_chars: int) -> list[str]:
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
    sub = client.user.subscription.get()
    used = sub.character_count
    limit = sub.character_limit
    return used, limit, limit - used


# ─── SRT generation ──────────────────────────────────────────────────────────

MAX_CUE_CHARS = 80
MAX_CUE_WORDS = 12
MAX_CUE_SECS = 7.0


def chars_to_words(alignment: dict, offset: float) -> list[dict]:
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
                if not text.startswith("<"):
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

    merged = []
    for w in words:
        if w["text"] in ("\u2014", "\u2013", "--") and merged:
            merged[-1]["text"] += " " + w["text"]
            merged[-1]["end"] = w["end"]
        else:
            merged.append(w)

    return merged


def format_srt_ts(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def generate_srt(chunks: list, durations: list[float],
                 chunk_dir: Path, output_path: Path):
    all_words = []
    offset = 0.0

    for c, dur in zip(chunks, durations):
        jp = chunk_dir / f"chunk_{c.index:03d}.json"
        if jp.exists():
            alignment = json.loads(jp.read_text())
            all_words.extend(chars_to_words(alignment, offset))
        offset += dur

    if not all_words:
        print("  No alignment data — skipping SRT generation")
        return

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

    for i in range(len(cues) - 1):
        if cues[i][-1]["end"] > cues[i + 1][0]["start"]:
            cues[i][-1] = {**cues[i][-1],
                           "end": cues[i + 1][0]["start"] - 0.05}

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

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    confirmed = "--confirm" in flags

    if not args:
        print("Usage: uv run narrate.py stories/{story} [--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    if not story_dir.is_dir():
        print(f"Error: not a directory: {story_dir}")
        sys.exit(1)

    # Load config
    config_path = story_dir / "config.json"
    if not config_path.exists():
        print(f"Error: config not found: {config_path}")
        sys.exit(1)
    config = json.loads(config_path.read_text())
    voice_id = config["voice_id"]
    title = config.get("title", story_dir.name)

    # Find input file: prefer annotated {name}.txt, fall back to clean.txt
    story_name = story_dir.name
    annotated = story_dir / f"{story_name}.txt"
    clean = story_dir / "clean.txt"

    if annotated.exists():
        input_file = annotated
        raw = input_file.read_text()
        chunks = parse_annotated_file(raw)
        has_annotations = True
    elif clean.exists():
        input_file = clean
        raw = input_file.read_text()
        chunks = parse_plain_file(raw)
        has_annotations = False
    else:
        print(f"Error: no input file found ({annotated} or {clean})")
        sys.exit(1)

    # Paths
    narration_dir = story_dir / "narration"
    narration_dir.mkdir(exist_ok=True)
    chunk_dir = narration_dir / "chunks"
    chunk_dir.mkdir(exist_ok=True)
    output_mp3 = narration_dir / "narration.mp3"
    output_srt = narration_dir / "subtitles.srt"

    def chunk_mp3_path(index: int) -> Path:
        return chunk_dir / f"chunk_{index:03d}.mp3"

    def chunk_json_path(index: int) -> Path:
        return chunk_dir / f"chunk_{index:03d}.json"

    total_chars = sum(len(c.text) for c in chunks)
    print(f"Story: {total_chars:,} chars across {len(chunks)} chunks")
    print(f"Input: {input_file}")
    print(f"Output: {output_mp3}")
    if has_annotations:
        print(f"Mode: annotated (voice directives active)")
    else:
        print(f"Mode: plain text (default voice settings)")
    print()

    # Identify pending / existing chunks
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

        print(f"\nNarrating {len(pending)} chunks ({chars_needed:,} chars)...\n")

        for i in pending:
            c = chunks[i]
            mp3 = chunk_mp3_path(c.index)

            prev_text = chunks[i - 1].text[-CONTEXT_CHARS:] if i > 0 else None
            next_text = (chunks[i + 1].text[:CONTEXT_CHARS]
                         if i < len(chunks) - 1 else None)

            label = f" ({c.section})" if c.section else ""
            print(f"  Chunk {i + 1}/{len(chunks)} — "
                  f"{len(c.text):,} chars, speed={c.voice.speed}{label}",
                  flush=True)

            kwargs: dict = dict(
                voice_id=voice_id,
                text=c.text,
                model_id=MODEL_ID,
                output_format=OUTPUT_FORMAT,
                voice_settings=c.voice.api_voice_settings(),
            )

            if prev_text:
                kwargs["previous_text"] = prev_text
            if next_text:
                kwargs["next_text"] = next_text

            result = client.text_to_speech.convert_with_timestamps(**kwargs)
            audio_data = base64.b64decode(result.audio_base64)
            mp3.write_bytes(audio_data)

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
    chapters: list[tuple[str, float, float]] = []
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

    metadata_file = chunk_dir / "ffmetadata.txt"
    meta_lines = [";FFMETADATA1", f"title={title}", ""]
    for ch_title, start_ms, end_ms in chapters:
        meta_lines.append("[CHAPTER]")
        meta_lines.append("TIMEBASE=1/1000")
        meta_lines.append(f"START={int(start_ms)}")
        meta_lines.append(f"END={int(end_ms)}")
        meta_lines.append(f"title={ch_title}")
        meta_lines.append("")
    metadata_file.write_text("\n".join(meta_lines))

    print(f"\nChapters ({len(chapters)}):")
    for ch_title, start_ms, end_ms in chapters:
        s = int(start_ms / 1000)
        print(f"  {s // 60:02d}:{s % 60:02d}  {ch_title}")

    filelist = chunk_dir / "filelist.txt"
    filelist.write_text("".join(f"file '{p}'\n" for p in all_mp3s))

    concat_tmp = chunk_dir / "concat_tmp.mp3"
    print(f"\nConcatenating {len(all_mp3s)} audio files...")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", str(filelist), "-c", "copy", str(concat_tmp)],
        capture_output=True, check=True,
    )

    print("Embedding chapter markers...")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(concat_tmp), "-i", str(metadata_file),
         "-map_metadata", "1", "-c", "copy", str(output_mp3)],
        capture_output=True, check=True,
    )
    concat_tmp.unlink()

    size_mb = output_mp3.stat().st_size / (1024 * 1024)
    print(f"\nOutput: {output_mp3} ({size_mb:.1f} MB)")

    # ── Generate SRT subtitles ──
    has_alignments = all(chunk_json_path(i).exists() for i in range(len(chunks)))
    if has_alignments:
        print("\nGenerating SRT subtitles...")
        generate_srt(chunks, durations, chunk_dir, output_srt)
    else:
        n_missing = sum(1 for i in range(len(chunks))
                        if not chunk_json_path(i).exists())
        print(f"\nSRT: {n_missing} chunks lack alignment data — "
              f"use generate_subtitles.py for STT-based subtitles")

    print("Done!")


if __name__ == "__main__":
    main()
