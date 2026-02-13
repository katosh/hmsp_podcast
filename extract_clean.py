#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Extract clean text from an annotated story file.

Reads {story_dir}/{story_name}.txt (e.g. stories/salon/salon.txt),
strips %% directive lines and <break> SSML tags, and writes
{story_dir}/clean.txt.

Usage:
  uv run extract_clean.py stories/salon
"""

import re
import sys
from pathlib import Path


def extract_clean(story_dir: Path) -> None:
    story_name = story_dir.name
    source = story_dir / f"{story_name}.txt"

    if not source.exists():
        print(f"Error: source file not found: {source}")
        sys.exit(1)

    raw = source.read_text()
    lines: list[str] = []

    for line in raw.splitlines():
        stripped = line.strip()
        # Skip directive lines
        if stripped.startswith("%%"):
            continue
        # Remove <break> SSML tags
        line = re.sub(r'<break\s+time="[^"]*"\s*/>', "", line)
        lines.append(line)

    # Collapse runs of 3+ blank lines to 2
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip() + "\n"

    output = story_dir / "clean.txt"
    output.write_text(text)
    print(f"  {source} → {output} ({len(text):,} chars)")


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run extract_clean.py stories/{story}")
        sys.exit(1)

    story_dir = Path(sys.argv[1])
    if not story_dir.is_dir():
        print(f"Error: not a directory: {story_dir}")
        sys.exit(1)

    extract_clean(story_dir)


if __name__ == "__main__":
    main()
