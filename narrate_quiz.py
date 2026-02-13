#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
"""Narrate only the quiz chapter and append it to the existing narration.

Extracts the Vocabulary Review section from the annotated source,
narrates it through ElevenLabs TTS, and appends to narration.mp3.
Updates the M4B with a new chapter marker.

Usage:
  uv run narrate_quiz.py stories/palimpsest              # dry-run
  uv run narrate_quiz.py stories/palimpsest --confirm     # narrate
"""

import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from elevenlabs import ElevenLabs
from elevenlabs.types import VoiceSettings

API_KEY = os.environ.get("ELEVEN_LABS_API_KEY", "")
MODEL_ID = "eleven_multilingual_v2"
OUTPUT_FORMAT = "mp3_44100_128"
MAX_CHARS = 4500
SILENCE_BEFORE_QUIZ = 5.0  # seconds of silence before quiz chapter


def parse_voice(line: str) -> dict:
    """Parse %% VOICE: line into settings dict."""
    settings = {}
    for item in line.split(":", 1)[1].split(","):
        item = item.strip()
        if "=" in item:
            k, v = item.split("=", 1)
            settings[k.strip()] = float(v.strip())
    return settings


def extract_quiz_text(source_path: Path) -> tuple[str, dict]:
    """Extract quiz chapter text and voice settings from annotated source."""
    raw = source_path.read_text()
    lines = raw.splitlines()

    # Find the Vocabulary Review section
    quiz_start = None
    voice_settings = {}
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("%% NOTE:") and "Vocabulary Review" in stripped:
            # Look backward for the VOICE directive
            for j in range(i - 1, max(0, i - 5), -1):
                if lines[j].strip().startswith("%% VOICE:"):
                    voice_settings = parse_voice(lines[j].strip())
                    break
            quiz_start = i + 1  # Start after the NOTE line
            break

    if quiz_start is None:
        print("Error: no Vocabulary Review section found")
        sys.exit(1)

    # Extract text from quiz_start to end, stripping directives
    quiz_lines = []
    for line in lines[quiz_start:]:
        stripped = line.strip()
        if stripped.startswith("%%"):
            continue
        quiz_lines.append(line)

    quiz_text = "\n".join(quiz_lines).strip()
    return quiz_text, voice_settings


def split_at_paragraphs(text: str, max_chars: int) -> list[str]:
    """Split text at paragraph boundaries."""
    paragraphs = text.split("\n\n")
    result = []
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


def ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(r.stdout)["format"]["duration"])


def main():
    if not API_KEY:
        print("Error: ELEVEN_LABS_API_KEY not set")
        sys.exit(1)

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    confirmed = "--confirm" in flags

    if not args:
        print("Usage: uv run narrate_quiz.py stories/{story} [--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    config = json.loads((story_dir / "config.json").read_text())
    voice_id = config["voice_id"]

    source_path = story_dir / f"{story_dir.name}.txt"
    narration_dir = story_dir / "narration"
    mp3_path = narration_dir / "narration.mp3"
    m4b_path = narration_dir / "narration.m4b"
    quiz_dir = narration_dir / "quiz_chunks"

    quiz_text, voice_cfg = extract_quiz_text(source_path)
    chunks = split_at_paragraphs(quiz_text, MAX_CHARS)
    total_chars = sum(len(c) for c in chunks)

    print(f"Quiz chapter: {total_chars:,} chars across {len(chunks)} chunks")
    print(f"Voice: stability={voice_cfg.get('stability', 0.55)} "
          f"style={voice_cfg.get('style', 0.20)} "
          f"speed={voice_cfg.get('speed', 0.90)}")
    print()

    for i, chunk in enumerate(chunks):
        preview = chunk[:80].replace("\n", " ")
        print(f"  Chunk {i + 1}: {len(chunk):,} chars  \"{preview}...\"")

    client = ElevenLabs(api_key=API_KEY)
    sub = client.user.subscription.get()
    remaining = sub.character_limit - sub.character_count
    print(f"\nElevenLabs credits: {remaining:,} remaining, {total_chars:,} needed")

    if total_chars > remaining:
        overage = total_chars - remaining
        cost = total_chars / 1000 * 0.15
        print(f"  Will exceed quota by {overage:,} chars (est. ${cost:.2f})")

    if not confirmed:
        print(f"\nRe-run with --confirm to narrate ({total_chars:,} credits).")
        sys.exit(0)

    # Narrate chunks
    quiz_dir.mkdir(exist_ok=True, parents=True)
    chunk_paths = []

    vs = VoiceSettings(
        stability=voice_cfg.get("stability", 0.55),
        similarity_boost=voice_cfg.get("similarity_boost", 0.75),
        style=voice_cfg.get("style", 0.20),
        speed=voice_cfg.get("speed", 0.90),
    )

    for i, chunk_text in enumerate(chunks):
        chunk_path = quiz_dir / f"quiz_{i:02d}.mp3"
        if chunk_path.exists() and chunk_path.stat().st_size > 1000:
            print(f"  Chunk {i + 1}: already exists, skipping")
            chunk_paths.append(chunk_path)
            continue

        prev_text = chunks[i - 1][-500:] if i > 0 else None
        next_text = chunks[i + 1][:500] if i < len(chunks) - 1 else None

        print(f"  Narrating chunk {i + 1}/{len(chunks)} "
              f"({len(chunk_text):,} chars)...", flush=True)

        kwargs = dict(
            voice_id=voice_id,
            text=chunk_text,
            model_id=MODEL_ID,
            output_format=OUTPUT_FORMAT,
            voice_settings=vs,
        )
        if prev_text:
            kwargs["previous_text"] = prev_text
        if next_text:
            kwargs["next_text"] = next_text

        result = client.text_to_speech.convert_with_timestamps(**kwargs)
        audio_data = base64.b64decode(result.audio_base_64)
        chunk_path.write_bytes(audio_data)

        # Save alignment data for subtitle generation
        if hasattr(result, "alignment") and result.alignment:
            alignment_data = {
                "characters": list(result.alignment.characters),
                "character_start_times_seconds": list(
                    result.alignment.character_start_times_seconds),
                "character_end_times_seconds": list(
                    result.alignment.character_end_times_seconds),
            }
            json_path = chunk_path.with_suffix(".json")
            json_path.write_text(json.dumps(alignment_data))

        print(f"    ✓ {len(audio_data):,} bytes")
        chunk_paths.append(chunk_path)

    # Concatenate quiz chunks
    quiz_concat = quiz_dir / "quiz_full.mp3"
    filelist = quiz_dir / "filelist.txt"
    filelist.write_text("".join(f"file '{p.resolve()}'\n" for p in chunk_paths))
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", str(filelist), "-c", "copy", str(quiz_concat)],
        capture_output=True, check=True,
    )
    quiz_dur = ffprobe_duration(quiz_concat)
    print(f"\nQuiz audio: {quiz_dur:.1f}s ({quiz_dur/60:.1f} min)")

    # Generate silence
    silence_path = quiz_dir / "silence.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi",
         "-i", f"anullsrc=r=44100:cl=stereo",
         "-t", str(SILENCE_BEFORE_QUIZ),
         "-c:a", "libmp3lame", "-b:a", "128k",
         str(silence_path)],
        capture_output=True, check=True,
    )

    # Append silence + quiz to main narration
    main_dur = ffprobe_duration(mp3_path)
    print(f"Main narration: {main_dur:.1f}s")

    append_list = quiz_dir / "append_list.txt"
    append_list.write_text(
        f"file '{mp3_path.resolve()}'\n"
        f"file '{silence_path.resolve()}'\n"
        f"file '{quiz_concat.resolve()}'\n"
    )

    combined = quiz_dir / "combined.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", str(append_list), "-c", "copy", str(combined)],
        capture_output=True, check=True,
    )

    new_dur = ffprobe_duration(combined)
    print(f"Combined: {new_dur:.1f}s ({new_dur/60:.1f} min)")

    # Replace narration.mp3
    import shutil
    shutil.move(str(combined), str(mp3_path))
    print(f"\n✓ Updated {mp3_path.name}")

    # Update chapter data
    quiz_start = main_dur + SILENCE_BEFORE_QUIZ
    adjusted_path = narration_dir / "chapters_adjusted.json"
    chapters = json.loads(adjusted_path.read_text())

    # Add Vocabulary Review chapter
    chapters.append({
        "title": "Vocabulary Review",
        "start": quiz_start,
        "end": new_dur,
    })
    adjusted_path.write_text(json.dumps(chapters, indent=2))
    print(f"  Added Vocabulary Review chapter at {quiz_start:.1f}s")

    # Rebuild M4B
    print("\nRebuilding M4B with quiz chapter...")
    meta_lines = [";FFMETADATA1",
                  f"title={config.get('title', 'Unknown')}",
                  f"artist={config.get('artist', '')}",
                  ""]

    chapter_names = {
        "Title": "Title",
        "Part 1": "Part I: The Nascent Discovery",
        "Part 2": "Part II: The Characters Emerge",
        "Part 3": "Part III: The Conspiracy Deepens",
        "Part 4": "Part IV: The Iconoclast's Warning",
        "Part 5": "Part V: The Gathering Storm",
        "Part 6": "Part VI: The Revelation",
        "Part 7": "Part VII: The Confrontation",
        "Part 8": "Part VIII: The Aftermath",
        "Part 9": "Part IX: Epilogue — Five Years Later",
        "Vocabulary Review": "Vocabulary Review",
    }

    for i, ch in enumerate(chapters):
        ch_title = chapter_names.get(ch["title"], ch["title"])
        start_ms = int(ch["start"] * 1000)
        end_ms = int(chapters[i + 1]["start"] * 1000) if i + 1 < len(chapters) else int(new_dur * 1000)
        meta_lines.extend([
            "[CHAPTER]", "TIMEBASE=1/1000",
            f"START={start_ms}", f"END={end_ms}",
            f"title={ch_title}", "",
        ])

    metadata_path = narration_dir / "ffmetadata.txt"
    metadata_path.write_text("\n".join(meta_lines))

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3_path), "-i", str(metadata_path),
         "-map_metadata", "1", "-c:a", "aac", "-b:a", "128k",
         "-movflags", "+faststart", str(m4b_path)],
        capture_output=True, check=True,
    )

    m4b_size = m4b_path.stat().st_size / (1024 * 1024)
    print(f"✓ {m4b_path.name} ({m4b_size:.1f} MB, {len(chapters)} chapters)")

    print("\nDone!")


if __name__ == "__main__":
    main()
