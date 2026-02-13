#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow", "httpx"]
# ///
"""Animate key story illustrations using Veo 3 image-to-video generation.

Loads animation specs from {story_dir}/animations.json. Source images from
{story_dir}/visuals/. Outputs .mp4 alongside the source PNGs.

Usage:
  uv run generate_animations.py stories/salon              # dry-run
  uv run generate_animations.py stories/salon --test       # animate first only
  uv run generate_animations.py stories/salon --confirm    # animate all
"""

import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from google import genai
from google.genai import types

API_KEY = os.environ.get("GOOGLE_API_KEY", "")
MODEL = "veo-3.0-generate-001"

DURATION_SECONDS = 8
ASPECT_RATIO = "16:9"
PERSON_GENERATION = "allow_adult"
POLL_INTERVAL = 15
MAX_POLL_TIME = 600


@dataclass
class AnimSpec:
    image_file: str
    tier: int
    motion_prompt: str
    loopable: bool = False


def load_animations(story_dir: Path) -> list[AnimSpec]:
    aj = json.loads((story_dir / "animations.json").read_text())
    return [AnimSpec(
        image_file=a["image_file"],
        tier=a["tier"],
        motion_prompt=a["motion_prompt"],
        loopable=a.get("loopable", False),
    ) for a in aj]


def animation_output_path(visuals_dir: Path, spec: AnimSpec) -> Path:
    base = spec.image_file.replace(".png", "")
    return visuals_dir / f"{base}.mp4"


def generate_animation(client, visuals_dir: Path, spec: AnimSpec) -> bool:
    out = animation_output_path(visuals_dir, spec)
    print(f"  {spec.image_file} (tier {spec.tier})", flush=True)

    image_path = visuals_dir / spec.image_file
    if not image_path.exists():
        print(f"    \u2717 Source image not found: {image_path}")
        return False

    image_bytes = image_path.read_bytes()

    try:
        operation = client.models.generate_videos(
            model=MODEL,
            prompt=spec.motion_prompt,
            image=types.Image(image_bytes=image_bytes, mime_type="image/png"),
            config=types.GenerateVideosConfig(
                personGeneration=PERSON_GENERATION,
                aspectRatio=ASPECT_RATIO,
                durationSeconds=DURATION_SECONDS,
                numberOfVideos=1,
            ),
        )
    except Exception as e:
        print(f"    \u2717 API call failed: {e}")
        return False

    elapsed = 0
    while not operation.done:
        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
        mins, secs = divmod(elapsed, 60)
        print(f"    \u23f3 generating... ({mins}m{secs:02d}s)", flush=True)
        try:
            operation = client.operations.get(operation)
        except Exception as e:
            print(f"    \u2717 Poll error: {e}")
            return False
        if elapsed >= MAX_POLL_TIME:
            print(f"    \u2717 Timed out after {MAX_POLL_TIME}s")
            return False

    if operation.error:
        print(f"    \u2717 Generation error: {operation.error}")
        return False

    result = operation.result
    if not result or not result.generated_videos:
        print(f"    \u2717 No videos in response")
        return False

    video = result.generated_videos[0]
    if video.video and video.video.video_bytes:
        out.write_bytes(video.video.video_bytes)
        size_kb = out.stat().st_size / 1024
        print(f"    \u2713 {size_kb:.0f} KB \u2192 {out.name}")
        return True
    elif video.video and video.video.uri:
        import httpx
        uri = video.video.uri
        separator = "&" if "?" in uri else "?"
        auth_url = f"{uri}{separator}key={API_KEY}"
        print(f"    \u2b07 downloading from API...", flush=True)
        try:
            resp = httpx.get(auth_url, timeout=120, follow_redirects=True)
            resp.raise_for_status()
            out.write_bytes(resp.content)
            size_mb = out.stat().st_size / (1024 * 1024)
            print(f"    \u2713 {size_mb:.1f} MB \u2192 {out.name}")
            return True
        except Exception as e:
            print(f"    \u2717 Download failed: {e}")
            return False
    else:
        print(f"    \u2717 No video bytes or URI in response")
        return False


def main():
    if not API_KEY:
        print("Error: GOOGLE_API_KEY not set")
        sys.exit(1)

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]

    if not args:
        print("Usage: uv run generate_animations.py stories/{story} [--test|--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    test_mode = "--test" in flags
    confirmed = "--confirm" in flags

    animations = load_animations(story_dir)
    visuals_dir = story_dir / "visuals"

    pending: list[AnimSpec] = []
    existing: list[AnimSpec] = []

    print(f"Animation plan: {len(animations)} scenes to animate\n")
    print(f"  Model: {MODEL}")
    print(f"  Duration: {DURATION_SECONDS}s per clip")
    print(f"  Resolution: {ASPECT_RATIO}\n")

    for tier in (1, 2, 3):
        tier_specs = [s for s in animations if s.tier == tier]
        if not tier_specs:
            continue
        tier_label = {1: "CRITICAL", 2: "HIGH IMPACT", 3: "ATMOSPHERIC"}[tier]
        print(f"  \u2500\u2500 Tier {tier}: {tier_label} \u2500\u2500")
        for spec in tier_specs:
            out = animation_output_path(visuals_dir, spec)
            done = out.exists() and out.stat().st_size > 1000
            (existing if done else pending).append(spec)
            status = "DONE" if done else "pending"
            loop = " [loop]" if spec.loopable else ""
            print(f"    [{status:>7s}] {spec.image_file}{loop}")
        print()

    print(f"  Animated: {len(existing)} done, {len(pending)} pending")

    if not pending:
        print("\nAll animations already generated.")
        sys.exit(0)

    if test_mode:
        client = genai.Client(api_key=API_KEY)
        spec = pending[0]
        print(f"\n\u2500\u2500 TEST MODE: animating {spec.image_file} only \u2500\u2500\n")
        ok = generate_animation(client, visuals_dir, spec)
        if ok:
            print(f"\n  Happy? \u2192 uv run generate_animations.py {story_dir} --confirm")
        sys.exit(0)
    elif not confirmed:
        print(f"\n  Workflow:")
        print(f"    1. uv run generate_animations.py {story_dir} --test")
        print(f"    2. uv run generate_animations.py {story_dir} --confirm")
        sys.exit(0)
    else:
        client = genai.Client(api_key=API_KEY)
        print(f"\nGenerating {len(pending)} animations...\n")
        success = 0
        failed = 0

        for spec in pending:
            if generate_animation(client, visuals_dir, spec):
                success += 1
            else:
                failed += 1
            time.sleep(2)

        print(f"\nAnimation complete: {success} succeeded, {failed} failed")
        if failed:
            print(f"  Re-run --confirm to retry failed animations.")


if __name__ == "__main__":
    main()
