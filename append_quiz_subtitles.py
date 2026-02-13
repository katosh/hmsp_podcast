#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Append quiz chapter subtitles to existing SRT using TTS alignment data.

Reads character-level alignment from quiz chunk JSON files, converts to
word-level timestamps, applies the quiz audio offset, and appends to
the existing subtitles.srt.

Usage:
  uv run append_quiz_subtitles.py stories/palimpsest
"""

import json
import re
import subprocess
import sys
from pathlib import Path

MAX_CUE_CHARS = 80
MAX_CUE_WORDS = 12
MAX_CUE_SECS = 7.0


def ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(r.stdout)["format"]["duration"])


def chars_to_words(alignment: dict, offset: float) -> list[dict]:
    """Convert character-level alignment to word-level timestamps."""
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
                # Skip SSML tags
                if not text.startswith("<") and not text.endswith("/>"):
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
        if not text.startswith("<") and not text.endswith("/>"):
            words.append({
                "text": text,
                "start": starts[word_start_idx] + offset,
                "end": ends[-1] + offset,
            })

    # Merge emdashes
    merged = []
    for w in words:
        if w["text"] in ("\u2014", "\u2013", "--") and merged:
            merged[-1]["text"] += " " + w["text"]
            merged[-1]["end"] = w["end"]
        else:
            merged.append(w)

    return merged


def format_ts(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run append_quiz_subtitles.py stories/{story}")
        sys.exit(1)

    story_dir = Path(sys.argv[1])
    narration_dir = story_dir / "narration"
    quiz_dir = narration_dir / "quiz_chunks"
    srt_path = narration_dir / "subtitles.srt"
    chapters_path = narration_dir / "chapters_adjusted.json"

    chapters = json.loads(chapters_path.read_text())
    quiz_chapter = [ch for ch in chapters if ch["title"] == "Vocabulary Review"]
    if not quiz_chapter:
        print("Error: no Vocabulary Review chapter found")
        sys.exit(1)

    quiz_start = quiz_chapter[0]["start"]
    print(f"Quiz chapter starts at {quiz_start:.1f}s")

    # Read chunk durations and alignment
    chunk_jsons = sorted(quiz_dir.glob("quiz_*.json"))
    chunk_mp3s = sorted(quiz_dir.glob("quiz_*.mp3"))

    all_words = []
    offset = quiz_start

    for json_path, mp3_path in zip(chunk_jsons, chunk_mp3s):
        alignment = json.loads(json_path.read_text())
        words = chars_to_words(alignment, offset)
        all_words.extend(words)
        dur = ffprobe_duration(mp3_path)
        print(f"  {json_path.name}: {len(words)} words, {dur:.1f}s")
        offset += dur

    print(f"\nTotal quiz words: {len(all_words)}")

    # Filter out SSML artifacts
    filtered = []
    ssml_pattern = re.compile(
        r'^<|/>$|^time=|^time$|^\d+\.\d+s"?$|^/&gt;$|^"?\d+\.?\d*s"?/?&gt;?$'
    )
    for w in all_words:
        text = w["text"].strip()
        if not text:
            continue
        # Skip break tag fragments
        if ssml_pattern.match(text):
            continue
        # Remove inline SSML fragments from word text
        text = re.sub(r'\s*time="[\d.]+s"\s*', ' ', text).strip()
        text = re.sub(r'\s*<break\s*', '', text).strip()
        text = re.sub(r'\s*/>\s*', '', text).strip()
        if not text:
            continue
        w = {**w, "text": text}
        filtered.append(w)

    print(f"After filtering SSML: {len(filtered)} words")

    # Group into cues
    cues: list[list[dict]] = []
    current: list[dict] = []
    current_chars = 0

    for w in filtered:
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
            cues[i][-1] = {**cues[i][-1], "end": cues[i + 1][0]["start"] - 0.05}

    print(f"Quiz cues: {len(cues)}")

    # Read existing SRT to find the last cue number
    existing = srt_path.read_text()
    existing_lines = existing.strip().split("\n")

    # Find last cue number
    last_num = 0
    for line in reversed(existing_lines):
        line = line.strip()
        if line.isdigit():
            last_num = int(line)
            break

    # Append quiz cues
    new_lines = []
    for i, cue in enumerate(cues, last_num + 1):
        start = format_ts(cue[0]["start"])
        end = format_ts(cue[-1]["end"])
        text = " ".join(w["text"] for w in cue)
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
        new_lines.append(str(i))
        new_lines.append(f"{start} --> {end}")
        new_lines.append(text)
        new_lines.append("")

    # Write combined SRT
    combined = existing.rstrip() + "\n\n" + "\n".join(new_lines)
    srt_path.write_text(combined, encoding="utf-8")

    total_cues = last_num + len(cues)
    size_kb = srt_path.stat().st_size / 1024
    print(f"\n✓ {srt_path.name} ({total_cues} total cues, {size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
