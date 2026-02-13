#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow"]
# ///
"""Generate podcast cover art for HMSP.

Square 3000x3000 artwork showing the diversity of topics
(historical, scientific, philosophical) unified by the theme
of rare vocabulary. Must be readable at small sizes.

This is a show-level asset, not per-story. Output goes to podcast/.

Usage:
  uv run generate_podcast_cover.py
"""

import io
import os
import sys
import time
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

API_KEY = os.environ.get("GOOGLE_API_KEY", "")
MODEL = "gemini-3-pro-image-preview"
SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_PNG = SCRIPT_DIR / "podcast" / "cover_hmsp.png"
OUTPUT_JPG = SCRIPT_DIR / "podcast" / "cover_hmsp.jpg"
JPEG_QUALITY = 92

PROMPT = """Design a square podcast cover art for a show called "HMSP" (which stands for Hippopotomonstrosesquippedaliophobia \u2014 the fear of long words).

The cover must:
- Feature the letters "HMSP" large and centered, in an elegant serif typeface
- Below in smaller text: "hippopotomonstrosesquippedaliophobia"
- Rich, dark background (deep navy or black) with golden/amber luminous elements
- Around the typography, arrange a subtle collage of visual motifs representing diverse knowledge domains: an antique globe, astronomical instruments, botanical illustrations, architectural fragments, chemical apparatus, ancient manuscripts, a compass rose, musical notation \u2014 all rendered as golden line art or faintly glowing etchings emerging from the dark background
- The overall effect should feel like a cabinet of curiosities illuminated by candlelight
- Clean, modern typography contrasting with classical imagery
- Must be readable when displayed at 100x100 pixels (the "HMSP" must dominate)
- Square 1:1 aspect ratio
- No photographic elements \u2014 entirely illustrated/designed
- Color palette: deep navy/black background, gold/amber/warm white for all elements
"""


def main():
    if not API_KEY:
        print("Error: GOOGLE_API_KEY not set")
        sys.exit(1)

    if OUTPUT_JPG.exists():
        print(f"Cover already exists: {OUTPUT_JPG}")
        print("Delete to regenerate.")
        sys.exit(0)

    OUTPUT_JPG.parent.mkdir(parents=True, exist_ok=True)
    client = genai.Client(api_key=API_KEY)

    print("Generating HMSP podcast cover art...")
    print(f"  Model: {MODEL}")
    print(f"  Output: {OUTPUT}")

    for attempt in range(5):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=PROMPT,
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                ),
            )
            break
        except Exception as e:
            if "503" in str(e) or "UNAVAILABLE" in str(e) or "429" in str(e):
                wait = 30 * (attempt + 1)
                print(f"  Model busy, retrying in {wait}s... (attempt {attempt + 1}/5)")
                time.sleep(wait)
            else:
                raise
    else:
        print("Error: model unavailable after 5 attempts")
        sys.exit(1)

    # Extract image from response
    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.mime_type.startswith("image/"):
            img = Image.open(io.BytesIO(part.inline_data.data))

            # Ensure square and upscale to 3000x3000
            w, h = img.size
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            img = img.crop((left, top, left + side, top + side))
            img = img.resize((3000, 3000), Image.LANCZOS)

            # Save lossless PNG archive
            img.save(OUTPUT_PNG, "PNG")
            png_kb = OUTPUT_PNG.stat().st_size / 1024

            # Save compressed JPEG for upload (podcast hosts have size limits)
            if img.mode != "RGB":
                img = img.convert("RGB")
            img.save(OUTPUT_JPG, "JPEG", quality=JPEG_QUALITY)
            jpg_kb = OUTPUT_JPG.stat().st_size / 1024

            print(f"\n\u2713 {OUTPUT_PNG.name} ({img.size[0]}x{img.size[1]}, {png_kb:.0f} KB)")
            print(f"\u2713 {OUTPUT_JPG.name} ({jpg_kb:.0f} KB) \u2190 use for upload")
            return

    print("Error: no image in response")
    if response.candidates[0].content.parts:
        for part in response.candidates[0].content.parts:
            if part.text:
                print(f"  Text: {part.text[:200]}")
    sys.exit(1)


if __name__ == "__main__":
    main()
