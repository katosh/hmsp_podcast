#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow"]
# ///
"""Generate period-authentic illustrations for a story.

Loads image specs from {story_dir}/visuals.json, style config from the same
file, reference images from {story_dir}/references/. Outputs to
{story_dir}/visuals/.

Usage:
  uv run generate_visuals.py stories/salon              # dry-run
  uv run generate_visuals.py stories/salon --test       # generate image #0 only
  uv run generate_visuals.py stories/salon --confirm    # generate all remaining
"""

import io
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

API_KEY = os.environ.get("GOOGLE_API_KEY", "")
MODEL = "gemini-3-pro-image-preview"
MAX_REFS_PER_CALL = 6


@dataclass
class ImageSpec:
    index: int
    name: str
    timestamp: str
    chapter: str
    prompt: str
    refs: list[str] = field(default_factory=list)
    skip_anchors: bool = False


DEFAULT_ANCHOR_LABEL = (
    "STYLE REFERENCE \u2014 use the period setting and warm golden "
    "lighting of these paintings, but render with the luminous "
    "atmospheric glow and smooth radiant gradients of Albert "
    "Bierstadt's Mount Corcoran. Light should feel epic and alive:"
)


def load_visuals_config(story_dir: Path) -> tuple[str, str, list[str], dict[str, str], list[ImageSpec]]:
    """Load visuals.json and return (style_prefix, anchor_label, style_anchors, ref_files, images)."""
    vj = json.loads((story_dir / "visuals.json").read_text())
    style_prefix = vj["style_prefix"]
    anchor_label = vj.get("style_anchor_label", DEFAULT_ANCHOR_LABEL)
    style_anchors = vj["style_anchors"]
    ref_files = vj["ref_files"]
    images = []
    for img in vj["images"]:
        images.append(ImageSpec(
            index=img["index"],
            name=img["name"],
            timestamp=img["timestamp"],
            chapter=img["chapter"],
            prompt=img["prompt"],
            refs=img.get("refs", []),
            skip_anchors=img.get("skip_anchors", False),
        ))
    return style_prefix, anchor_label, style_anchors, ref_files, images


def load_reference(refs_dir: Path, filename: str, max_edge: int = 1024) -> Image.Image:
    path = refs_dir / filename
    if not path.exists():
        raise FileNotFoundError(f"Reference not found: {path}")
    img = Image.open(path)
    img.thumbnail((max_edge, max_edge), Image.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def output_path(visuals_dir: Path, spec: ImageSpec) -> Path:
    return visuals_dir / f"{spec.index:02d}_{spec.name}.png"


def build_contents(spec: ImageSpec, anchor_images: list[Image.Image],
                   style_prefix: str, anchor_label: str,
                   style_anchors: list[str],
                   ref_files: dict[str, str], refs_dir: Path) -> list:
    parts: list = []

    if not spec.skip_anchors and anchor_images:
        parts.append(anchor_label)
        for img in anchor_images:
            parts.append(img)

    scene_refs = []
    for ref_key in spec.refs:
        filename = ref_files.get(ref_key)
        if not filename:
            print(f"    Warning: unknown ref key '{ref_key}'")
            continue
        if filename in style_anchors and not spec.skip_anchors:
            continue
        try:
            scene_refs.append(load_reference(refs_dir, filename))
        except FileNotFoundError as e:
            print(f"    Warning: {e}")

    if scene_refs:
        parts.append(
            "CHARACTER/SCENE REFERENCE \u2014 use these for accurate faces, "
            "costumes, settings, and architectural details:"
        )
        for img in scene_refs:
            parts.append(img)

    if spec.skip_anchors:
        parts.append(f"Generate this scene:\n\n{spec.prompt}")
    else:
        parts.append(
            f"Generate this scene in the style shown above:\n\n"
            f"{style_prefix}\n\n{spec.prompt}"
        )

    return parts


def extract_image(response) -> Image.Image | None:
    if not response.candidates:
        return None
    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            return Image.open(io.BytesIO(part.inline_data.data))
    return None


def generate_with_retry(client, contents, config, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=MODEL, contents=contents, config=config,
            )
            img = extract_image(response)
            if img is not None:
                return img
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
        print("Usage: uv run generate_visuals.py stories/{story} [--test|--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    test_mode = "--test" in flags
    confirmed = "--confirm" in flags

    style_prefix, anchor_label, style_anchors, ref_files, images = load_visuals_config(story_dir)
    refs_dir = story_dir / "references"
    visuals_dir = story_dir / "visuals"
    visuals_dir.mkdir(exist_ok=True)

    # Load style anchor images
    print("Loading style anchor images...")
    anchor_images = []
    for filename in style_anchors:
        try:
            anchor_images.append(load_reference(refs_dir, filename))
            print(f"  \u2713 {filename}")
        except FileNotFoundError as e:
            print(f"  \u2717 {e}")
            sys.exit(1)

    # Plan output
    pending: list[int] = []
    existing: list[int] = []

    print(f"\nImage plan: {len(images)} images \u2192 {visuals_dir}/\n")
    for spec in images:
        out = output_path(visuals_dir, spec)
        done = out.exists() and out.stat().st_size > 1000
        (existing if done else pending).append(spec.index)
        status = "DONE" if done else "pending"
        ref_str = ", ".join(spec.refs) if spec.refs else "none"
        print(f"  {spec.index:2d}. [{status:>7s}]  {spec.timestamp}  "
              f"{spec.name}  refs=[{ref_str}]")

    print(f"\n  Total: {len(images)} | Done: {len(existing)} | "
          f"Pending: {len(pending)}")

    if not pending:
        print("\nAll images already generated.")
    elif test_mode:
        client = genai.Client(api_key=API_KEY)
        config = types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"])
        test_idx = pending[0]
        spec = images[test_idx]
        print(f"\n\u2500\u2500 TEST MODE: generating image #{test_idx} only \u2500\u2500\n")

        contents = build_contents(spec, anchor_images, style_prefix,
                                  anchor_label, style_anchors,
                                  ref_files, refs_dir)
        img = generate_with_retry(client, contents, config)
        out = output_path(visuals_dir, spec)

        if img is not None:
            img.save(out, "PNG")
            w, h = img.size
            size_kb = out.stat().st_size / 1024
            print(f"    \u2713 {w}\u00d7{h} ({size_kb:.0f} KB) \u2192 {out.name}")
            print(f"\n  Review: {out}")
            print(f"  Remaining: {len(pending) - 1} images")
            print(f"\n  Happy? \u2192 uv run generate_visuals.py {story_dir} --confirm")
        else:
            print(f"    \u2717 FAILED")
        sys.exit(0)
    elif not confirmed:
        est_cost = len(pending) * 0.14
        print(f"\n  Estimated cost: ~${est_cost:.2f} ({len(pending)} images)")
        print(f"\n  Workflow:")
        print(f"    1. uv run generate_visuals.py {story_dir} --test")
        print(f"    2. uv run generate_visuals.py {story_dir} --confirm")
        sys.exit(0)
    else:
        client = genai.Client(api_key=API_KEY)
        config = types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"])
        print(f"\nGenerating {len(pending)} images...\n")
        success = 0
        failed = 0

        for i in pending:
            spec = images[i]
            out = output_path(visuals_dir, spec)
            print(f"  [{spec.index:2d}/{len(images) - 1}] {spec.name} "
                  f"({spec.chapter})...", flush=True)

            contents = build_contents(spec, anchor_images, style_prefix,
                                      anchor_label, style_anchors,
                                      ref_files, refs_dir)
            img = generate_with_retry(client, contents, config)

            if img is not None:
                img.save(out, "PNG")
                w, h = img.size
                size_kb = out.stat().st_size / 1024
                print(f"    \u2713 {w}\u00d7{h} ({size_kb:.0f} KB) \u2192 {out.name}")
                success += 1
            else:
                print(f"    \u2717 FAILED")
                failed += 1
            time.sleep(1.0)

        print(f"\nGeneration complete: {success} succeeded, {failed} failed")

    # Write manifest
    manifest = []
    for spec in images:
        out = output_path(visuals_dir, spec)
        entry = {
            "index": spec.index,
            "name": spec.name,
            "file": out.name if out.exists() else None,
            "timestamp": spec.timestamp,
            "chapter": spec.chapter,
            "prompt": spec.prompt,
            "refs": spec.refs,
        }
        if out.exists():
            img = Image.open(out)
            entry["width"] = img.size[0]
            entry["height"] = img.size[1]
            entry["size_bytes"] = out.stat().st_size
        manifest.append(entry)

    manifest_path = visuals_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"\nManifest: {manifest_path}")

    generated = sum(1 for m in manifest if m["file"] is not None)
    print(f"Images:   {generated}/{len(images)} present in {visuals_dir}/")
    print("Done!")


if __name__ == "__main__":
    main()
