#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow"]
# ///
"""Generate a YouTube thumbnail for a story.

Loads prompt and character refs from {story_dir}/config.json. Style anchors
from {story_dir}/visuals.json. Outputs to {story_dir}/visuals/thumbnail.png.

Usage:
  uv run generate_thumbnail.py stories/salon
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


def load_reference(refs_dir: Path, filename: str, max_edge: int = 1024) -> Image.Image:
    path = refs_dir / filename
    img = Image.open(path)
    img.thumbnail((max_edge, max_edge), Image.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def main():
    if not API_KEY:
        print("Error: GOOGLE_API_KEY not set")
        sys.exit(1)

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("Usage: uv run generate_thumbnail.py stories/{story}")
        sys.exit(1)

    story_dir = Path(args[0])
    config = json.loads((story_dir / "config.json").read_text())
    thumbnail_cfg = config.get("thumbnail")
    if not thumbnail_cfg:
        print(f"Error: no thumbnail config in {story_dir}/config.json")
        sys.exit(1)

    refs_dir = story_dir / "references"
    visuals_dir = story_dir / "visuals"
    visuals_dir.mkdir(exist_ok=True)
    out_path = visuals_dir / "thumbnail.png"

    if out_path.exists():
        print(f"Thumbnail already exists: {out_path}")
        print("Delete it to regenerate.")
        sys.exit(0)

    # Load style anchors from visuals.json if available
    visuals_json = story_dir / "visuals.json"
    style_anchors = []
    if visuals_json.exists():
        vj = json.loads(visuals_json.read_text())
        for filename in vj.get("style_anchors", []):
            try:
                style_anchors.append(load_reference(refs_dir, filename))
            except Exception:
                pass

    # Load character refs
    char_refs = []
    for filename in thumbnail_cfg.get("character_refs", []):
        try:
            char_refs.append(load_reference(refs_dir, filename))
        except Exception:
            pass

    contents: list = []
    if style_anchors:
        contents.append(
            "STYLE REFERENCE \u2014 use the period setting and warm golden "
            "lighting of these paintings, but render with the luminous "
            "atmospheric glow and smooth radiant gradients of Albert "
            "Bierstadt's Mount Corcoran. Light should feel epic and alive:"
        )
        for img in style_anchors:
            contents.append(img)
    if char_refs:
        contents.append(
            "CHARACTER REFERENCE \u2014 the central figure should resemble "
            "this person in face and clothing:"
        )
        for img in char_refs:
            contents.append(img)

    contents.append(f"Generate this scene:\n\n{thumbnail_cfg['prompt']}")

    client = genai.Client(api_key=API_KEY)
    config_gen = types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"])

    print("Generating thumbnail...", flush=True)

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL, contents=contents, config=config_gen,
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data is not None:
                    img = Image.open(io.BytesIO(part.inline_data.data))
                    img.save(out_path, "PNG")
                    w, h = img.size
                    size_kb = out_path.stat().st_size / 1024
                    print(f"  \u2713 {w}\u00d7{h} ({size_kb:.0f} KB) \u2192 {out_path}")
                    return
            print(f"  No image in response (attempt {attempt + 1})")
        except Exception as e:
            print(f"  Error: {e} (attempt {attempt + 1})")
        time.sleep(2)

    print("Failed to generate thumbnail after 3 attempts.")
    sys.exit(1)


if __name__ == "__main__":
    main()
