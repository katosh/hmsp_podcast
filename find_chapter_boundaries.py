#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Find chapter boundaries from STT output and clean text.

Reads stt.json word-level timestamps and identifies chapter boundaries
by matching "Part" keywords in the transcription.

Usage:
  uv run find_chapter_boundaries.py stories/palimpsest
"""

import json
import sys
from pathlib import Path


def find_chapters(words: list[dict]) -> list[dict]:
    """Find chapter boundaries from STT word list."""
    # Filter to non-empty words
    clean = [(i, w) for i, w in enumerate(words) if w["text"].strip()]

    chapters = []

    # Title is everything before the first "Part"
    title_end = None
    for ci, (i, w) in enumerate(clean):
        if w["text"].strip().lower() == "part":
            title_end = ci
            break

    if title_end is None:
        print("Error: no 'Part' keyword found in STT")
        sys.exit(1)

    # Add title chapter
    last_title_word = clean[title_end - 1][1]
    chapters.append({
        "title": "Title",
        "start": 0.0,
        "end": last_title_word["end"],
    })

    # Find each "Part" keyword
    part_starts = []
    for ci, (i, w) in enumerate(clean):
        if w["text"].strip().lower() == "part":
            part_starts.append(ci)

    for pi, ci in enumerate(part_starts):
        part_word = clean[ci][1]
        part_start = part_word["start"]

        # Find the chapter title end: words after "Part X:" up to first
        # lowercase word (start of body text). Chapter titles have mostly
        # capitalized words.
        title_end_ci = ci + 1
        # Skip the number word ("One:", "Two:", "1:", etc.)
        if title_end_ci < len(clean):
            title_end_ci += 1  # skip number
        # Skip title words (look for pattern break)
        while title_end_ci < len(clean):
            w_text = clean[title_end_ci][1]["text"].strip()
            # Chapter title words are capitalized, end with period
            if w_text.endswith(".") or w_text.endswith(":"):
                title_end_ci += 1
                break
            if title_end_ci > ci + 8:  # Safety limit
                break
            title_end_ci += 1

        header_end = clean[min(title_end_ci, len(clean) - 1) - 1][1]["end"]

        # Chapter end is the start of the next Part, or end of audio
        if pi + 1 < len(part_starts):
            next_ci = part_starts[pi + 1]
            # End is the last word before the next Part
            prev = clean[next_ci - 1][1]
            ch_end = prev["end"]
        else:
            # Last chapter ends at end of audio
            ch_end = clean[-1][1]["end"]

        # Extract title text from STT
        title_words = []
        for j in range(ci, min(title_end_ci, len(clean))):
            title_words.append(clean[j][1]["text"].strip())
        title_text = " ".join(w for w in title_words if w)

        part_num = pi + 1
        chapters.append({
            "title": f"Part {part_num}",
            "title_text": title_text,
            "start": part_start,
            "header_end": header_end,
            "end": ch_end,
        })

    return chapters


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run find_chapter_boundaries.py stories/{story}")
        sys.exit(1)

    story_dir = Path(sys.argv[1])
    stt_path = story_dir / "narration" / "stt.json"
    output_path = story_dir / "narration" / "chapters.json"

    if not stt_path.exists():
        print(f"Error: STT file not found: {stt_path}")
        sys.exit(1)

    words = json.loads(stt_path.read_text())
    print(f"Loaded {len(words)} STT words")

    chapters = find_chapters(words)
    output_path.write_text(json.dumps(chapters, indent=2))

    print(f"\nChapters ({len(chapters)}):")
    for ch in chapters:
        start_m = int(ch["start"] // 60)
        start_s = int(ch["start"] % 60)
        end_m = int(ch["end"] // 60)
        end_s = int(ch["end"] % 60)
        dur = ch["end"] - ch["start"]
        text = ch.get("title_text", ch["title"])
        print(f"  {start_m:02d}:{start_s:02d} - {end_m:02d}:{end_s:02d}  "
              f"({dur:.0f}s)  {text}")

    print(f"\nSaved to {output_path}")


if __name__ == "__main__":
    main()
