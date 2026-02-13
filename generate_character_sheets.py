#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow"]
# ///
"""Generate character reference sheets for a story.

Creates multi-angle character sheets showing face (front + three-quarter),
full body, and signature styling. Used as references for consistent character
appearance across all subsequent illustrations.

Reads character specs from {story_dir}/visuals.json["characters"].

Usage:
  uv run generate_character_sheets.py stories/palimpsest              # dry run
  uv run generate_character_sheets.py stories/palimpsest --test        # first pending
  uv run generate_character_sheets.py stories/palimpsest --confirm     # all pending
"""

import io
import json
import os
import sys
import time
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

API_KEY = os.environ.get("GOOGLE_API_KEY", "")
MODEL = "gemini-3-pro-image-preview"

SHEET_PROMPT_PREFIX = (
    "Generate a photorealistic character reference sheet on a clean white background. "
    "Arrange THREE views side by side, left to right:\n\n"
    "LEFT: Head and shoulders FRONT VIEW — neutral expression, clear even lighting, "
    "detailed face showing bone structure, skin texture, eye colour, hair.\n\n"
    "CENTER: Head and shoulders THREE-QUARTER VIEW — slight turn to the right, "
    "same lighting, showing the profile of the nose and jaw.\n\n"
    "RIGHT: FULL BODY standing pose — head to toe, showing build, posture, "
    "proportions, and complete signature outfit with all accessories.\n\n"
    "All three views must show the SAME person with identical features, colouring, "
    "and costume. Photorealistic rendering — real skin texture, real fabric texture, "
    "real hair. No illustration, no cartoon, no painting style.\n\n"
)


def load_characters(story_dir: Path) -> list[dict]:
    """Load character specs from visuals.json."""
    vj = json.loads((story_dir / "visuals.json").read_text())
    return vj.get("characters", [])


def load_image(path: Path, max_edge: int = 1024) -> Image.Image:
    """Load and resize a reference image."""
    if not path.exists():
        raise FileNotFoundError(f"Reference not found: {path}")
    img = Image.open(path)
    img.thumbnail((max_edge, max_edge), Image.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def build_contents(char: dict, story_dir: Path) -> list:
    """Build the multi-part content for the Gemini API call."""
    parts: list = []

    # Include inspiration reference images if provided
    inspiration_refs = char.get("inspiration_refs", [])
    inspiration_label = char.get("inspiration_label", "")

    if inspiration_refs and inspiration_label:
        parts.append(inspiration_label)
        for ref_path in inspiration_refs:
            full_path = story_dir / ref_path
            try:
                parts.append(load_image(full_path))
            except FileNotFoundError as e:
                print(f"    Warning: {e}")

    # Build the character sheet prompt
    prompt = SHEET_PROMPT_PREFIX + char["prompt"]
    parts.append(prompt)

    return parts


def extract_image(response) -> Image.Image | None:
    """Extract the generated image from the API response."""
    if not response.candidates:
        return None
    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            return Image.open(io.BytesIO(part.inline_data.data))
    return None


def generate_with_retry(client, contents, config, max_retries=3):
    """Generate content with retry logic for rate limits and errors."""
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=MODEL, contents=contents, config=config,
            )
            img = extract_image(response)
            if img is not None:
                return img
            # Log any text response for debugging
            for part in response.candidates[0].content.parts:
                if part.text:
                    print(f"    Model text: {part.text[:200]}")
            if attempt < max_retries - 1:
                print(f"    No image in response, retrying ({attempt + 1})...")
                time.sleep(2 ** attempt)
        except Exception as e:
            err = str(e)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                wait = 2 ** (attempt + 2)
                print(f"    Rate limited, waiting {wait}s...")
                time.sleep(wait)
            elif "500" in err or "503" in err:
                wait = 2 ** (attempt + 1)
                print(f"    Server error, retrying in {wait}s... ({err[:100]})")
                time.sleep(wait)
            else:
                print(f"    Error: {err[:200]}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    return None
    return None


def main():
    if not API_KEY:
        print("Error: GOOGLE_API_KEY not set")
        sys.exit(1)

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]

    if not args:
        print("Usage: uv run generate_character_sheets.py stories/{story} "
              "[--test|--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    test_mode = "--test" in flags
    confirmed = "--confirm" in flags

    characters = load_characters(story_dir)
    if not characters:
        print("No characters found in visuals.json")
        sys.exit(1)

    sheets_dir = story_dir / "character_sheets"
    sheets_dir.mkdir(exist_ok=True)

    # Plan output
    pending: list[dict] = []
    existing: list[dict] = []

    print(f"Character sheets: {len(characters)} characters "
          f"→ {sheets_dir}/\n")
    for char in characters:
        out = sheets_dir / f"{char['name']}.png"
        done = out.exists() and out.stat().st_size > 1000
        (existing if done else pending).append(char)
        status = "DONE" if done else "pending"
        refs = char.get("inspiration_refs", [])
        refs_str = ", ".join(Path(r).name for r in refs) if refs else "none"
        print(f"  [{status:>7s}]  {char['display_name']:30s}  "
              f"refs=[{refs_str}]")

    print(f"\n  Total: {len(characters)} | Done: {len(existing)} | "
          f"Pending: {len(pending)}")

    if not pending:
        print("\nAll character sheets already generated.")
    elif test_mode:
        client = genai.Client(api_key=API_KEY)
        config = types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
        )
        char = pending[0]
        out = sheets_dir / f"{char['name']}.png"
        print(f"\n── TEST MODE: generating {char['display_name']} only ──\n")

        contents = build_contents(char, story_dir)
        img = generate_with_retry(client, contents, config)

        if img is not None:
            img.save(out, "PNG")
            w, h = img.size
            size_kb = out.stat().st_size / 1024
            print(f"    ✓ {w}×{h} ({size_kb:.0f} KB) → {out.name}")
            print(f"\n  Review: {out}")
            print(f"  Remaining: {len(pending) - 1} characters")
            print(f"\n  Happy? → uv run generate_character_sheets.py "
                  f"{story_dir} --confirm")
        else:
            print("    ✗ FAILED")
        sys.exit(0)
    elif not confirmed:
        est_cost = len(pending) * 0.14
        print(f"\n  Estimated cost: ~${est_cost:.2f} "
              f"({len(pending)} characters)")
        print(f"\n  Workflow:")
        print(f"    1. uv run generate_character_sheets.py "
              f"{story_dir} --test")
        print(f"    2. uv run generate_character_sheets.py "
              f"{story_dir} --confirm")
        sys.exit(0)
    else:
        client = genai.Client(api_key=API_KEY)
        config = types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
        )
        print(f"\nGenerating {len(pending)} character sheets...\n")
        success = 0
        failed = 0

        for char in pending:
            out = sheets_dir / f"{char['name']}.png"
            print(f"  {char['display_name']}...", flush=True)

            contents = build_contents(char, story_dir)
            img = generate_with_retry(client, contents, config)

            if img is not None:
                img.save(out, "PNG")
                w, h = img.size
                size_kb = out.stat().st_size / 1024
                print(f"    ✓ {w}×{h} ({size_kb:.0f} KB) → {out.name}")
                success += 1
            else:
                print("    ✗ FAILED")
                failed += 1
            time.sleep(1.0)

        print(f"\nGeneration complete: {success} succeeded, {failed} failed")

    print("Done!")


if __name__ == "__main__":
    main()
