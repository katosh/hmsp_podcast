#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow"]
# ///
"""Generate a YouTube thumbnail for "The Salon on the Rue Saint-Honoré".

Usage:
  uv run generate_thumbnail.py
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

REFS_DIR = Path("/Users/dotto/Projects/english/references")
OUTPUT_DIR = Path("/Users/dotto/Projects/english/visuals")

STYLE_ANCHORS = [
    "10_salon_geoffrin_lemonnier.jpg",
    "18_experiment_airpump_wright.jpg",
]

THUMBNAIL_PROMPT = (
    "A YouTube thumbnail for a historical audiobook. The image is a grand "
    "18th-century Parisian salon painting with elegant title text woven "
    "into the composition.\n\n"

    "SCENE: A large man in a rumpled blue-grey robe stands center-frame, "
    "one arm raised in passionate mid-gesture, face alight with conviction. "
    "Around him in a wide semicircle, men and women in silk and powdered "
    "wigs lean forward from gilded fauteuils. A crystal chandelier blazes "
    "overhead. The room is flooded with luminous golden atmospheric haze "
    "— light pours through tall windows, catching every surface in amber "
    "and gold. High contrast between golden light and rich shadow.\n\n"

    "TEXT — rendered in elegant cream/ivory serif lettering with subtle "
    "warm shadow, integrated naturally into the painting's composition:\n"
    "• Top of image, large and prominent: THE SALON\n"
    "• Below that, smaller elegant serif: on the Rue Saint-Honoré\n"
    "• Bottom of image, small refined caps: PARIS · 1753–1794\n\n"

    "The text should look like it belongs in the painting — as if it were "
    "the title of a classic novel or museum exhibition poster. The letters "
    "must be perfectly spelled and legible even at small sizes. "
    "16:9 cinematic widescreen. No canvas texture, no grain."
)


def load_reference(filename: str, max_edge: int = 1024) -> Image.Image:
    path = REFS_DIR / filename
    img = Image.open(path)
    img.thumbnail((max_edge, max_edge), Image.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def main():
    if not API_KEY:
        print("Error: GOOGLE_API_KEY not set")
        sys.exit(1)

    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = OUTPUT_DIR / "thumbnail.png"

    if out_path.exists():
        print(f"Thumbnail already exists: {out_path}")
        print("Delete it to regenerate.")
        sys.exit(0)

    print("Loading style anchors...")
    anchors = [load_reference(f) for f in STYLE_ANCHORS]
    diderot = load_reference("02_diderot_vanloo.jpg")

    contents: list = [
        "STYLE REFERENCE — use the period setting and warm golden "
        "lighting of these paintings, but render with the luminous "
        "atmospheric glow and smooth radiant gradients of Albert "
        "Bierstadt's Mount Corcoran. Light should feel epic and alive:",
        anchors[0],
        anchors[1],
        "CHARACTER REFERENCE — the central figure should resemble "
        "this man (Diderot) in face and clothing:",
        diderot,
        f"Generate this scene:\n\n{THUMBNAIL_PROMPT}",
    ]

    client = genai.Client(api_key=API_KEY)
    config = types.GenerateContentConfig(
        response_modalities=["TEXT", "IMAGE"],
    )

    print("Generating thumbnail...", flush=True)

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL, contents=contents, config=config,
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data is not None:
                    img = Image.open(io.BytesIO(part.inline_data.data))
                    img.save(out_path, "PNG")
                    w, h = img.size
                    size_kb = out_path.stat().st_size / 1024
                    print(f"  ✓ {w}×{h} ({size_kb:.0f} KB) → {out_path}")
                    return
            print(f"  No image in response (attempt {attempt + 1})")
        except Exception as e:
            print(f"  Error: {e} (attempt {attempt + 1})")
        time.sleep(2)

    print("Failed to generate thumbnail after 3 attempts.")
    sys.exit(1)


if __name__ == "__main__":
    main()
