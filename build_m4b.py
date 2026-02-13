#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Build an M4B audiobook with chapter markers from adjusted chapters.

Reads chapters_adjusted.json (produced by insert_chapter_silence.py) and
creates an M4B audiobook with embedded chapter markers.

Usage:
  uv run build_m4b.py stories/palimpsest
"""

import json
import subprocess
import sys
from pathlib import Path

CHAPTER_NAMES = {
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
}


def ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(r.stdout)["format"]["duration"])


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run build_m4b.py stories/{story}")
        sys.exit(1)

    story_dir = Path(sys.argv[1])
    narration_dir = story_dir / "narration"
    mp3_path = narration_dir / "narration.mp3"
    chapters_path = narration_dir / "chapters_adjusted.json"
    config_path = story_dir / "config.json"
    m4b_path = narration_dir / "narration.m4b"

    if not mp3_path.exists():
        print(f"Error: {mp3_path} not found")
        sys.exit(1)
    if not chapters_path.exists():
        print(f"Error: {chapters_path} not found")
        sys.exit(1)

    chapters = json.loads(chapters_path.read_text())
    config = json.loads(config_path.read_text())
    title = config.get("title", story_dir.name)
    artist = config.get("artist", "")
    duration = ffprobe_duration(mp3_path)

    print(f"Source: {mp3_path} ({duration:.1f}s)")
    print(f"Title: {title}")
    print(f"Chapters: {len(chapters)}")
    print()

    # Build ffmetadata
    meta_lines = [";FFMETADATA1", f"title={title}", f"artist={artist}", ""]
    for i, ch in enumerate(chapters):
        ch_title = CHAPTER_NAMES.get(ch["title"], ch["title"])
        start_ms = int(ch["start"] * 1000)
        # End is start of next chapter, or end of audio
        if i + 1 < len(chapters):
            end_ms = int(chapters[i + 1]["start"] * 1000)
        else:
            end_ms = int(duration * 1000)

        meta_lines.append("[CHAPTER]")
        meta_lines.append("TIMEBASE=1/1000")
        meta_lines.append(f"START={start_ms}")
        meta_lines.append(f"END={end_ms}")
        meta_lines.append(f"title={ch_title}")
        meta_lines.append("")

        start_m = int(ch["start"] // 60)
        start_s = int(ch["start"] % 60)
        end_m = int(end_ms / 1000 // 60)
        end_s = int(end_ms / 1000 % 60)
        print(f"  {start_m:02d}:{start_s:02d} - {end_m:02d}:{end_s:02d}  {ch_title}")

    metadata_path = narration_dir / "ffmetadata.txt"
    metadata_path.write_text("\n".join(meta_lines))
    print(f"\nWrote {metadata_path.name}")

    # Build M4B: convert MP3 to AAC in M4A/M4B container with chapters
    print("Building M4B...")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3_path), "-i", str(metadata_path),
         "-map_metadata", "1", "-c:a", "aac", "-b:a", "128k",
         "-movflags", "+faststart",
         str(m4b_path)],
        capture_output=True, check=True,
    )

    size_mb = m4b_path.stat().st_size / (1024 * 1024)
    print(f"\n✓ {m4b_path.name} ({size_mb:.1f} MB)")

    # Verify chapters
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_chapters", str(m4b_path)],
        capture_output=True, text=True, check=True,
    )
    m4b_chapters = json.loads(r.stdout)["chapters"]
    print(f"  Verified: {len(m4b_chapters)} chapters embedded")


if __name__ == "__main__":
    main()
