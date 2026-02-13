#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow", "httpx"]
# ///
"""Animate key story illustrations using Veo 3 image-to-video generation.

Prioritized animation plan — scenes ranked by narrative impact. Images not
animated remain as stills for Ken Burns treatment in the video editor.

Usage:
  uv run generate_animations.py              # dry-run — shows animation plan
  uv run generate_animations.py --test       # animate first scene only (API check)
  uv run generate_animations.py --confirm    # animate all planned scenes

Features:
  - Tiered priority: critical → high-impact → nice-to-have
  - Resumable: skips existing .mp4 files
  - Async polling with progress updates
  - Detailed per-scene motion descriptions optimized for Veo
"""

import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from google import genai
from google.genai import types

# ─── Configuration ───────────────────────────────────────────────────────────

API_KEY = os.environ.get("GOOGLE_API_KEY", "")
MODEL = "veo-3.0-generate-001"

VISUALS_DIR = Path("/Users/dotto/Projects/english/visuals")

# Veo generation settings
DURATION_SECONDS = 8        # Each clip length
ASPECT_RATIO = "16:9"
PERSON_GENERATION = "allow_adult"

# Polling
POLL_INTERVAL = 15          # seconds between status checks
MAX_POLL_TIME = 600         # 10 minutes max wait per video


# ─── Animation specifications ────────────────────────────────────────────────
#
# Design principles:
#   - Camera motion: slow and deliberate (Ken Burns style, not handheld)
#   - Subject motion: subtle and atmospheric (flicker, drift, sway — not action)
#   - Loop-friendly: scenes that bookend in similar states can loop in the editor
#   - Veo prompt: describe ONLY the motion, not the scene content (image provides that)
#
# Tier 1: Structural scenes — opening, climax, ending. Must animate.
# Tier 2: Key emotional beats where motion deepens the story.
# Tier 3: Atmospheric scenes where motion adds immersion.

@dataclass
class AnimSpec:
    image_index: int        # Index in the visuals/ directory (00-29)
    image_file: str         # Filename in visuals/
    tier: int               # 1 = critical, 2 = high, 3 = nice-to-have
    motion_prompt: str      # Veo prompt describing desired motion
    loopable: bool = False  # Whether the clip is designed to loop seamlessly
    notes: str = ""         # Human notes on why this is animated


ANIMATIONS: list[AnimSpec] = [

    # ── Tier 1: Structural (opening / climax / ending) ───────────────────

    AnimSpec(
        image_index=0,
        image_file="00_title_empty_salon.png",
        tier=1,
        motion_prompt=(
            "Very slow gentle push-in toward the fireplace. Firelight "
            "flickers warmly, casting dancing shadows on the walls and "
            "ceiling. The chandelier candles glow with subtle flicker. "
            "Faint dust motes drift through the golden light. The room "
            "breathes with warm, living firelight. Atmosphere is still "
            "and expectant. No people, no sudden movement."
        ),
        loopable=True,
        notes="Title card — first thing the viewer sees. Looping firelight "
              "under the title text. Sets the tone for the entire video.",
    ),

    AnimSpec(
        image_index=25,
        image_file="25_bastille_storming.png",
        tier=1,
        motion_prompt=(
            "The crowd surges forward toward the fortress in a slow, "
            "relentless wave. Thick cannon smoke drifts and billows across "
            "the scene from left to right. Pikes and weapons sway above "
            "the crowd. A flash of cannon fire illuminates the smoke. "
            "The golden sunset light behind the fortress intensifies. "
            "Dramatic, chaotic, revolutionary energy."
        ),
        loopable=False,
        notes="The climax of the story — the world these intellectuals "
              "built is being torn down. Maximum dramatic motion.",
    ),

    AnimSpec(
        image_index=28,
        image_file="28_empty_salon_end.png",
        tier=1,
        motion_prompt=(
            "Extremely slow push-in. Dust motes drift lazily through "
            "shafts of pale light from the shuttered windows. The single "
            "candle on the table gutters and flickers, threatening to go "
            "out — its flame leans and recovers. Faint light shifts "
            "through the shutters as if clouds pass outside. Deep "
            "stillness. Melancholy. The room is haunted by absence."
        ),
        loopable=True,
        notes="Mirror of the title card — the same room, now abandoned. "
              "Emotional ending. The guttering candle IS the Enlightenment.",
    ),

    # ── Tier 2: Key emotional beats ──────────────────────────────────────

    AnimSpec(
        image_index=1,
        image_file="01_pont_neuf_arrival.png",
        tier=2,
        motion_prompt=(
            "Wind blows through the scene — the woman's hair and dress "
            "flutter, clouds move across the sky, the Seine flows beneath "
            "the bridge. Pedestrians and carriages move slowly across the "
            "bridge. The golden atmospheric haze shifts gently. A blustery "
            "March day — everything is alive with wind and motion."
        ),
        loopable=False,
        notes="Opening scene — the viewer arrives in Paris with Marguerite. "
              "Wind and motion establish the living, breathing city.",
    ),

    AnimSpec(
        image_index=20,
        image_file="20_voltaire_funeral.png",
        tier=2,
        motion_prompt=(
            "The funeral procession moves slowly from right to left — "
            "the carriage and horses advance at a walking pace. Torch "
            "flames flicker and gutter, smoke drifting upward into the "
            "twilight sky. Onlookers shift and bow their heads as the "
            "cortège passes. The sky deepens from purple to dark blue. "
            "Solemn, stately, mournful."
        ),
        loopable=False,
        notes="A turning point — Voltaire's death marks the end of an era. "
              "The slow procession is inherently cinematic.",
    ),

    AnimSpec(
        image_index=17,
        image_file="17_julie_deathbed.png",
        tier=2,
        motion_prompt=(
            "Almost completely still. The single candle flame flickers "
            "gently, making shadows shift slowly across the walls and "
            "faces. The man at the bedside breathes — the faintest rise "
            "and fall of his shoulders. The woman in bed is motionless. "
            "No camera movement. Profound stillness is the point. "
            "Only the candle lives."
        ),
        loopable=True,
        notes="The most emotionally devastating scene. The ABSENCE of "
              "motion is the animation — only the candle flicker.",
    ),

    AnimSpec(
        image_index=26,
        image_file="26_marguerite_at_window.png",
        tier=2,
        motion_prompt=(
            "Slow, almost imperceptible push-in toward the window. "
            "Outside, distant smoke from the Bastille rises and drifts "
            "across the sky. Light shifts through the window as smoke "
            "passes — rays of light appear and fade. The woman is still, "
            "a silhouette. Curtain edges sway faintly. Contemplative."
        ),
        loopable=True,
        notes="Marguerite watching the world change — the personal "
              "perspective on the Revolution. Interior stillness vs. "
              "exterior upheaval.",
    ),

    # ── Tier 3: Atmospheric immersion ────────────────────────────────────

    AnimSpec(
        image_index=23,
        image_file="23_frozen_seine.png",
        tier=3,
        motion_prompt=(
            "Bank fires flicker and crackle, sending sparks upward. "
            "Smoke from the fires drifts across the ice. People on the "
            "frozen river shift their weight and warm their hands. "
            "Breath mist rises from the figures. Grey clouds drift slowly "
            "behind Notre-Dame. Bitter cold atmosphere — everything is "
            "sluggish and muted except the fire."
        ),
        loopable=True,
        notes="The frozen Seine — an extraordinary image of crisis. "
              "Fire and ice create natural animation.",
    ),

    AnimSpec(
        image_index=4,
        image_file="04_diderot_holding_forth.png",
        tier=3,
        motion_prompt=(
            "Diderot gestures expressively as he speaks — his hands "
            "move with rhetorical emphasis. Golden light rays through "
            "the window shift subtly as dust motes drift through them. "
            "Listeners react — a head tilts, someone leans forward, "
            "a smile forms. The candles in the room flicker softly. "
            "Intellectual energy and warmth."
        ),
        loopable=False,
        notes="Diderot in his element — the intellectual heart of the "
              "story. Gesture and reaction bring the salon to life.",
    ),

    AnimSpec(
        image_index=22,
        image_file="22_bread_crisis.png",
        tier=3,
        motion_prompt=(
            "The queue shifts forward slowly — people shuffle their "
            "feet on frosty cobblestones. Breath mist rises from the "
            "gaunt figures. A soldier adjusts his grip on his weapon. "
            "Grey sky darkens slightly. Wind catches threadbare clothing. "
            "Tension and desperation in every small movement."
        ),
        loopable=True,
        notes="Social crisis — the queue that never ends. Subtle "
              "shuffling motion conveys endless, grinding desperation.",
    ),
]


# ─── Helpers ─────────────────────────────────────────────────────────────────

def animation_output_path(spec: AnimSpec) -> Path:
    base = spec.image_file.replace(".png", "")
    return VISUALS_DIR / f"{base}.mp4"


def load_image_bytes(spec: AnimSpec) -> tuple[bytes, str]:
    """Load source image as bytes + mime type."""
    path = VISUALS_DIR / spec.image_file
    if not path.exists():
        raise FileNotFoundError(f"Source image not found: {path}")
    return path.read_bytes(), "image/png"


def generate_animation(
    client: genai.Client,
    spec: AnimSpec,
) -> bool:
    """Generate a single animation. Returns True on success."""
    out = animation_output_path(spec)
    print(f"  [{spec.image_index:2d}] {spec.image_file} (tier {spec.tier})",
          flush=True)

    image_bytes, mime_type = load_image_bytes(spec)

    try:
        operation = client.models.generate_videos(
            model=MODEL,
            prompt=spec.motion_prompt,
            image=types.Image(
                image_bytes=image_bytes,
                mime_type=mime_type,
            ),
            config=types.GenerateVideosConfig(
                personGeneration=PERSON_GENERATION,
                aspectRatio=ASPECT_RATIO,
                durationSeconds=DURATION_SECONDS,
                numberOfVideos=1,
            ),
        )
    except Exception as e:
        print(f"    ✗ API call failed: {e}")
        return False

    # Poll for completion
    elapsed = 0
    while not operation.done:
        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
        mins, secs = divmod(elapsed, 60)
        print(f"    ⏳ generating... ({mins}m{secs:02d}s)", flush=True)
        try:
            operation = client.operations.get(operation)
        except Exception as e:
            print(f"    ✗ Poll error: {e}")
            return False

        if elapsed >= MAX_POLL_TIME:
            print(f"    ✗ Timed out after {MAX_POLL_TIME}s")
            return False

    # Check for errors
    if operation.error:
        print(f"    ✗ Generation error: {operation.error}")
        return False

    # Save result
    result = operation.result
    if not result or not result.generated_videos:
        print(f"    ✗ No videos in response")
        return False

    video = result.generated_videos[0]
    if video.video and video.video.video_bytes:
        out.write_bytes(video.video.video_bytes)
        size_kb = out.stat().st_size / 1024
        print(f"    ✓ {size_kb:.0f} KB → {out.name}")
        return True
    elif video.video and video.video.uri:
        # Video is at a URI — download with API key auth
        import httpx
        uri = video.video.uri
        separator = "&" if "?" in uri else "?"
        auth_url = f"{uri}{separator}key={API_KEY}"
        print(f"    ⬇ downloading from API...", flush=True)
        try:
            resp = httpx.get(auth_url, timeout=120, follow_redirects=True)
            resp.raise_for_status()
            out.write_bytes(resp.content)
            size_mb = out.stat().st_size / (1024 * 1024)
            print(f"    ✓ {size_mb:.1f} MB → {out.name}")
            return True
        except Exception as e:
            print(f"    ✗ Download failed: {e}")
            return False
    else:
        print(f"    ✗ No video bytes or URI in response")
        return False


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    if not API_KEY:
        print("Error: GOOGLE_API_KEY not set")
        sys.exit(1)

    test_mode = "--test" in sys.argv
    confirmed = "--confirm" in sys.argv

    # ── Plan output ──
    pending: list[AnimSpec] = []
    existing: list[AnimSpec] = []

    print(f"Animation plan: {len(ANIMATIONS)} scenes to animate\n")
    print(f"  Model: {MODEL}")
    print(f"  Duration: {DURATION_SECONDS}s per clip")
    print(f"  Resolution: {ASPECT_RATIO}\n")

    for tier in (1, 2, 3):
        tier_specs = [s for s in ANIMATIONS if s.tier == tier]
        tier_label = {1: "CRITICAL", 2: "HIGH IMPACT", 3: "ATMOSPHERIC"}[tier]
        print(f"  ── Tier {tier}: {tier_label} ──")
        for spec in tier_specs:
            out = animation_output_path(spec)
            done = out.exists() and out.stat().st_size > 1000
            (existing if done else pending).append(spec)
            status = "DONE" if done else "pending"
            loop = " [loop]" if spec.loopable else ""
            print(f"    {spec.image_index:2d}. [{status:>7s}] "
                  f"{spec.image_file}{loop}")
            print(f"        {spec.notes[:80]}")
        print()

    still_count = 30 - len(ANIMATIONS)
    print(f"  Animated: {len(existing)} done, {len(pending)} pending")
    print(f"  Still images (Ken Burns in editor): {still_count}")

    if not pending:
        print("\nAll animations already generated.")
        sys.exit(0)

    if test_mode:
        # ── Test: animate first pending scene only ──
        client = genai.Client(api_key=API_KEY)
        spec = pending[0]
        print(f"\n── TEST MODE: animating image #{spec.image_index} only ──\n")
        print(f"  Motion: {spec.motion_prompt[:100]}...")
        print()

        ok = generate_animation(client, spec)
        out = animation_output_path(spec)
        remaining = len(pending) - (1 if ok else 0)

        print(f"\n── Test complete ──")
        if ok:
            print(f"  Review: {out}")
            print(f"  Remaining: {remaining} animations")
            print(f"\n  Happy? → uv run generate_animations.py --confirm")
            print(f"  Redo?  → rm {out} && uv run generate_animations.py --test")
        else:
            print(f"  Animation failed. Check model availability and quota.")
        sys.exit(0)

    elif not confirmed:
        print(f"\n  Workflow:")
        print(f"    1. uv run generate_animations.py --test      # API check")
        print(f"    2. uv run generate_animations.py --confirm   # generate all")
        sys.exit(0)

    else:
        # ── Generate all pending animations ──
        client = genai.Client(api_key=API_KEY)
        print(f"\nGenerating {len(pending)} animations...\n")
        success = 0
        failed = 0

        for spec in pending:
            if generate_animation(client, spec):
                success += 1
            else:
                failed += 1
            # Brief pause between submissions
            time.sleep(2)

        print(f"\nAnimation complete: {success} succeeded, {failed} failed")
        if failed:
            print(f"  Re-run --confirm to retry failed animations.")


if __name__ == "__main__":
    main()
