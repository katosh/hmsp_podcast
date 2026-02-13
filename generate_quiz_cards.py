#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["Pillow"]
# ///
"""Generate quiz card overlay images for the vocabulary review chapter.

Reads quiz entries from config.json["video"]["quiz"], loads the referenced
scene image for each question, and generates question/answer card pairs
with text overlaid on a darkened version of the scene.

Usage:
  uv run generate_quiz_cards.py stories/salon              # dry-run
  uv run generate_quiz_cards.py stories/salon --confirm     # generate all
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Card dimensions — match story illustrations (16:9)
CARD_W, CARD_H = 1376, 768

# Colors
GOLD = (218, 175, 72)
WHITE = (255, 255, 255)
LIGHT_GREY = (200, 200, 200)
OVERLAY_DARK = (0, 0, 0, 180)      # question card: heavy darken
OVERLAY_MEDIUM = (0, 0, 0, 140)    # answer card: moderate darken


def find_font(size: int, italic: bool = False) -> ImageFont.FreeTypeFont:
    """Find a suitable serif font, falling back through common system paths."""
    candidates = []
    if italic:
        candidates = [
            # macOS
            "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf",
            "/Library/Fonts/Georgia Italic.ttf",
            "/System/Library/Fonts/Times.ttc",
            # Linux
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
        ]
    else:
        candidates = [
            # macOS
            "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
            "/Library/Fonts/Georgia Bold.ttf",
            "/System/Library/Fonts/Times.ttc",
            # Linux
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        ]

    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)

    # Final fallback: try common font names via Pillow
    for name in ["Times New Roman", "Georgia", "DejaVu Serif", "Liberation Serif"]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue

    # Last resort: default font (bitmap, less pretty but functional)
    return ImageFont.load_default()


def find_regular_font(size: int) -> ImageFont.FreeTypeFont:
    """Find a regular (non-bold) serif font for body text."""
    candidates = [
        "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
        "/Library/Fonts/Georgia.ttf",
        "/System/Library/Fonts/Times.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    for name in ["Times New Roman", "Georgia", "DejaVu Serif"]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap_text(text: str, font: ImageFont.FreeTypeFont,
              max_width: int) -> list[str]:
    """Word-wrap text to fit within max_width pixels."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        bbox = font.getbbox(test)
        if bbox[2] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_text_block(draw: ImageDraw.ImageDraw, lines: list[str],
                    font: ImageFont.FreeTypeFont, color: tuple,
                    center_x: int, start_y: int,
                    line_spacing: int = 8) -> int:
    """Draw centered text lines, return y position after last line."""
    y = start_y
    for line in lines:
        bbox = font.getbbox(line)
        w = bbox[2] - bbox[0]
        x = center_x - w // 2
        draw.text((x, y), line, fill=color, font=font)
        y += bbox[3] - bbox[1] + line_spacing
    return y


def load_scene_image(visuals_dir: Path, manifest: list[dict],
                     image_idx: int) -> Image.Image:
    """Load and resize a scene image to card dimensions."""
    entry = None
    for m in manifest:
        if m["index"] == image_idx:
            entry = m
            break
    if entry is None or entry.get("file") is None:
        raise FileNotFoundError(
            f"Image index {image_idx} not found in manifest")
    path = visuals_dir / entry["file"]
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {path}")
    img = Image.open(path).convert("RGBA")
    if img.size != (CARD_W, CARD_H):
        img = img.resize((CARD_W, CARD_H), Image.LANCZOS)
    return img


def generate_question_card(scene: Image.Image, word: str,
                           question: str) -> Image.Image:
    """Generate a question card with darkened scene background."""
    card = scene.copy()

    # Apply dark overlay
    overlay = Image.new("RGBA", (CARD_W, CARD_H), OVERLAY_DARK)
    card = Image.alpha_composite(card, overlay)
    card = card.convert("RGB")

    draw = ImageDraw.Draw(card)
    center_x = CARD_W // 2
    margin = 120

    # Word in large gold text
    word_font = find_font(72)
    word_bbox = word_font.getbbox(word)
    word_w = word_bbox[2] - word_bbox[0]
    draw.text((center_x - word_w // 2, 160), word,
              fill=GOLD, font=word_font)

    # Question text in white
    question_font = find_regular_font(38)
    q_lines = wrap_text(question, question_font, CARD_W - 2 * margin)
    draw_text_block(draw, q_lines, question_font, WHITE,
                    center_x, 320, line_spacing=12)

    # "Take a moment to think..." in smaller italic
    hint_font = find_font(28, italic=True)
    hint = "Take a moment to think..."
    hint_bbox = hint_font.getbbox(hint)
    hint_w = hint_bbox[2] - hint_bbox[0]
    draw.text((center_x - hint_w // 2, 620), hint,
              fill=LIGHT_GREY, font=hint_font)

    return card


def generate_cover_card(scene: Image.Image) -> Image.Image:
    """Generate a cover card for the quiz intro narration."""
    card = scene.copy()

    # Apply dark overlay (same as question cards)
    overlay = Image.new("RGBA", (CARD_W, CARD_H), OVERLAY_DARK)
    card = Image.alpha_composite(card, overlay)
    card = card.convert("RGB")

    draw = ImageDraw.Draw(card)
    center_x = CARD_W // 2
    margin = 160

    # Title in large gold text
    title_font = find_font(64)
    title = "Vocabulary Review"
    title_bbox = title_font.getbbox(title)
    title_w = title_bbox[2] - title_bbox[0]
    draw.text((center_x - title_w // 2, 160), title,
              fill=GOLD, font=title_font)

    # Bullet points describing the quiz format
    body_font = find_regular_font(32)
    bullets = [
        "Listen for each word in context",
        "Think about its meaning",
        "Hear the definition revealed",
    ]
    y = 340
    for bullet in bullets:
        text = f"\u2022  {bullet}"
        bbox = body_font.getbbox(text)
        w = bbox[2] - bbox[0]
        x = center_x - w // 2
        draw.text((x, y), text, fill=WHITE, font=body_font)
        y += bbox[3] - bbox[1] + 20

    # Subtitle at bottom
    hint_font = find_font(28, italic=True)
    hint = "18 words from the story"
    hint_bbox = hint_font.getbbox(hint)
    hint_w = hint_bbox[2] - hint_bbox[0]
    draw.text((center_x - hint_w // 2, 600), hint,
              fill=LIGHT_GREY, font=hint_font)

    return card


def generate_answer_card(scene: Image.Image, word: str,
                         definition: str) -> Image.Image:
    """Generate an answer card with moderately darkened scene background."""
    card = scene.copy()

    # Apply medium overlay (lighter than question)
    overlay = Image.new("RGBA", (CARD_W, CARD_H), OVERLAY_MEDIUM)
    card = Image.alpha_composite(card, overlay)
    card = card.convert("RGB")

    draw = ImageDraw.Draw(card)
    center_x = CARD_W // 2
    margin = 120

    # Word in large gold text
    word_font = find_font(72)
    word_bbox = word_font.getbbox(word)
    word_w = word_bbox[2] - word_bbox[0]
    draw.text((center_x - word_w // 2, 180), word,
              fill=GOLD, font=word_font)

    # Definition in white
    def_font = find_regular_font(42)
    d_lines = wrap_text(definition, def_font, CARD_W - 2 * margin)

    # Center the definition vertically in the middle zone
    line_h = def_font.getbbox("Ag")[3] - def_font.getbbox("Ag")[1]
    total_h = len(d_lines) * (line_h + 12) - 12
    start_y = (CARD_H // 2) - total_h // 2 + 40
    draw_text_block(draw, d_lines, def_font, WHITE,
                    center_x, start_y, line_spacing=12)

    return card


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    confirmed = "--confirm" in flags

    if not args:
        print("Usage: uv run generate_quiz_cards.py stories/{story} "
              "[--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    config = json.loads((story_dir / "config.json").read_text())
    quiz = config.get("video", {}).get("quiz")
    if not quiz:
        print(f"Error: no video.quiz config in {story_dir}/config.json")
        sys.exit(1)

    visuals_dir = story_dir / "visuals"
    quiz_dir = visuals_dir / "quiz"
    manifest_path = visuals_dir / "manifest.json"

    if not manifest_path.exists():
        print(f"Error: {manifest_path} not found (run generate_visuals.py "
              "first)")
        sys.exit(1)

    manifest = json.loads(manifest_path.read_text())

    # Check cover card status
    cover_path = quiz_dir / "cover.png"
    cover_done = cover_path.exists() and cover_path.stat().st_size > 1000

    # Plan output
    print(f"Quiz cards: 1 cover + {len(quiz)} questions \u00d7 2 = "
          f"{1 + len(quiz) * 2} images \u2192 {quiz_dir}/\n")

    cover_status = "DONE" if cover_done else "pending"
    print(f"  cover [{cover_status:>7s}]  Vocabulary Review intro card")

    pending = []
    existing = []
    for i, q in enumerate(quiz):
        q_path = quiz_dir / f"q_{i:02d}_{q['word']}.png"
        a_path = quiz_dir / f"a_{i:02d}_{q['word']}.png"
        q_done = q_path.exists() and q_path.stat().st_size > 1000
        a_done = a_path.exists() and a_path.stat().st_size > 1000
        done = q_done and a_done

        status = "DONE" if done else "pending"
        (existing if done else pending).append(i)
        print(f"  {i:2d}. [{status:>7s}]  {q['word']:<20s}  "
              f"image={q['image']:2d}  {q['question']}")

    print(f"\n  Total: 1 cover + {len(quiz)} pairs | "
          f"Done: {int(cover_done)} + {len(existing)} | "
          f"Pending: {int(not cover_done)} + {len(pending)}")

    if not pending and cover_done:
        print("\nAll quiz cards already generated.")
        sys.exit(0)

    if not confirmed:
        print(f"\n  uv run generate_quiz_cards.py {story_dir} --confirm")
        sys.exit(0)

    # Generate
    quiz_dir.mkdir(parents=True, exist_ok=True)
    gen_count = len(pending) * 2 + (0 if cover_done else 1)
    print(f"\nGenerating {gen_count} quiz card images...\n")

    # Generate cover card
    if not cover_done:
        cover_scene = load_scene_image(visuals_dir, manifest, 0)
        cover_card = generate_cover_card(cover_scene)
        cover_card.save(cover_path, "PNG")
        cover_kb = cover_path.stat().st_size / 1024
        print(f"  [cover] Vocabulary Review  {cover_kb:.0f}KB  \u2713")

    # Cache loaded scene images to avoid reloading
    scene_cache: dict[int, Image.Image] = {}
    success = 0
    failed = 0

    for i in pending:
        q = quiz[i]
        img_idx = q["image"]

        # Load scene image (with cache)
        if img_idx not in scene_cache:
            try:
                scene_cache[img_idx] = load_scene_image(
                    visuals_dir, manifest, img_idx)
            except FileNotFoundError as e:
                print(f"  [{i:2d}] {q['word']} \u2014 SKIP ({e})")
                failed += 1
                continue

        scene = scene_cache[img_idx]

        # Generate question card
        q_path = quiz_dir / f"q_{i:02d}_{q['word']}.png"
        if not (q_path.exists() and q_path.stat().st_size > 1000):
            q_card = generate_question_card(scene, q["word"], q["question"])
            q_card.save(q_path, "PNG")

        # Generate answer card
        a_path = quiz_dir / f"a_{i:02d}_{q['word']}.png"
        if not (a_path.exists() and a_path.stat().st_size > 1000):
            a_card = generate_answer_card(scene, q["word"], q["definition"])
            a_card.save(a_path, "PNG")

        q_kb = q_path.stat().st_size / 1024
        a_kb = a_path.stat().st_size / 1024
        print(f"  [{i:2d}] {q['word']:<20s}  "
              f"q={q_kb:.0f}KB  a={a_kb:.0f}KB  \u2713")
        success += 1

    print(f"\nGeneration complete: {success} pairs succeeded, "
          f"{failed} failed")
    print(f"Output: {quiz_dir}/")
    print("Done!")


if __name__ == "__main__":
    main()
