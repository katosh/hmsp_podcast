#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Assemble the final YouTube video from illustrations + audiobook.

Combines 30 period illustrations (with Ken Burns pan/zoom) and 8 animated
sequences with the 1-hour narration. Animated scenes blend in and out of
their still counterparts — the "painting comes alive" effect.

Usage:
  uv run assemble_video.py              # dry-run — shows timeline
  uv run assemble_video.py --confirm    # build the video

Requires: ffmpeg, ffprobe in PATH
"""

import json
import shutil
import subprocess
import sys
import time as time_mod
from pathlib import Path

# ─── Configuration ───────────────────────────────────────────────────────────

VISUALS_DIR = Path("/Users/dotto/Projects/english/visuals")
AUDIO_FILE = Path("/Users/dotto/Projects/english/story3_narration.m4b")
OUTPUT_FILE = VISUALS_DIR / "story3_final.mp4"
SEGMENTS_DIR = VISUALS_DIR / "segments"

FPS = 24
WIDTH, HEIGHT = 1280, 720
FADE_DUR = 1.5      # Cross-fade duration for still↔animation transitions
ANIM_DUR = 8.0      # Each animation clip length
CRF = "18"
PRESET = "fast"

# Chapter → image indices (matching the visual plan)
CHAPTER_IMAGES = [
    [0],                # Title
    [1, 2, 3],          # Part I
    [4, 5, 6],          # Part II
    [7, 8, 9],          # Part III
    [10, 11],           # Part IV
    [12, 13, 14],       # Part V
    [15, 16, 17],       # Part VI
    [18, 19, 20],       # Part VII
    [21, 22, 23],       # Part VIII
    [24, 25, 26],       # Part IX
    [27, 28, 29],       # Part X
]

# Image files in order (read from manifest at runtime)
IMAGE_FILES: list[str] = []

# Usable animations (pont_neuf #1 and bastille #25 excluded)
ANIMATIONS = {
    0:  {"file": "00_title_empty_salon.mp4", "loopable": True},
    4:  {"file": "04_diderot_holding_forth.mp4", "loopable": False},
    17: {"file": "17_julie_deathbed.mp4", "loopable": True},
    20: {"file": "20_voltaire_funeral.mp4", "loopable": False},
    22: {"file": "22_bread_crisis.mp4", "loopable": True},
    23: {"file": "23_frozen_seine.mp4", "loopable": True},
    26: {"file": "26_marguerite_at_window.mp4", "loopable": True},
    28: {"file": "28_empty_salon_end.mp4", "loopable": True},
}

# Ken Burns presets — cycle for variety
KB_PRESETS = ["zoom_in", "pan_right", "zoom_out", "pan_left"]


# ─── ffmpeg helpers ──────────────────────────────────────────────────────────

def ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", str(path)],
        capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def ffprobe_chapters(path: Path) -> list[dict]:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_chapters", str(path)],
        capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["chapters"]


def run_ffmpeg(args: list[str], desc: str = ""):
    """Run ffmpeg with error handling."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"    ffmpeg error{' (' + desc + ')' if desc else ''}:")
        print(f"    {r.stderr[:500]}")
        raise RuntimeError(f"ffmpeg failed: {desc}")


# ─── Ken Burns ───────────────────────────────────────────────────────────────

def zoompan_filter(duration: float, preset: str) -> str:
    """Generate zoompan filter string for Ken Burns effect.

    Uses ow/oh (output width/height from the s= parameter) for correct
    centering regardless of input resolution. Source images are upscaled
    to UPSCALE_W before zoompan for smooth subpixel motion — at 5120px,
    a pan across a 140-second segment at 24fps yields ~1.2 pixels of
    travel per frame (vs. ~0.4 at 2560, which causes visible stepping).
    """
    frames = int(duration * FPS)
    if preset == "zoom_in":
        z = f"'1.0+0.15*(on/{frames})'"
        x = "'(iw-ow/zoom)/2'"
        y = "'(ih-oh/zoom)/2'"
    elif preset == "zoom_out":
        z = f"'1.15-0.15*(on/{frames})'"
        x = "'(iw-ow/zoom)/2'"
        y = "'(ih-oh/zoom)/2'"
    elif preset == "pan_right":
        z = "'1.15'"
        x = f"'(iw-ow/zoom)*(on/{frames})'"
        y = "'(ih-oh/zoom)/2'"
    else:  # pan_left
        z = "'1.15'"
        x = f"'(iw-ow/zoom)*(1-on/{frames})'"
        y = "'(ih-oh/zoom)/2'"
    return f"zoompan=z={z}:x={x}:y={y}:d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}"


UPSCALE_W = 5120  # Source upscale for smooth subpixel Ken Burns motion


def create_zoompan_clip(image_path: Path, duration: float,
                        preset: str, output: Path):
    """Create a Ken Burns clip from a still image."""
    zp = zoompan_filter(duration, preset)
    run_ffmpeg([
        "-i", str(image_path),
        "-vf", f"scale={UPSCALE_W}:-1,{zp}",
        "-c:v", "libx264", "-preset", PRESET, "-crf", CRF,
        "-pix_fmt", "yuv420p", str(output),
    ], f"zoompan {output.name}")


def prepare_anim_clip(anim_path: Path, duration: float, output: Path):
    """Scale and trim animation clip to match segment format."""
    run_ffmpeg([
        "-i", str(anim_path),
        "-vf", f"scale={WIDTH}:{HEIGHT},fps={FPS}",
        "-c:v", "libx264", "-preset", PRESET, "-crf", CRF,
        "-pix_fmt", "yuv420p", "-t", str(duration),
        str(output),
    ], f"prep anim {output.name}")


# ─── Animation timing ────────────────────────────────────────────────────────

def calculate_insertions(duration: float, loopable: bool) -> list[float]:
    """When (in seconds) to blend the animation into the still.

    Returns timestamps within the segment where animation should appear.
    Each animation lasts ANIM_DUR seconds with FADE_DUR cross-fades.
    """
    if duration <= ANIM_DUR + 4:
        return [0]  # Too short — just use animation

    if not loopable:
        return [duration * 0.4]

    # Loopable: insert every ~35-40s with spacing
    insertions = []
    first = max(10.0, duration * 0.25)
    insertions.append(first)
    t = first + ANIM_DUR + 30.0
    while t + ANIM_DUR < duration - 8:
        insertions.append(t)
        t += ANIM_DUR + 30.0
    return insertions


# ─── Segment creation ────────────────────────────────────────────────────────

def chain_xfade(clip_paths: list[Path], output: Path):
    """Join clips with cross-fade transitions."""
    if len(clip_paths) == 1:
        shutil.copy(clip_paths[0], output)
        return

    durations = [ffprobe_duration(p) for p in clip_paths]
    n = len(clip_paths)

    # Build xfade filter chain
    filters = []
    offset = durations[0] - FADE_DUR
    prev = "[0:v]"
    for i in range(1, n):
        curr = f"[{i}:v]"
        out = "[out]" if i == n - 1 else f"[v{i}]"
        filters.append(
            f"{prev}{curr}xfade=transition=fade"
            f":duration={FADE_DUR}:offset={offset:.3f}{out}"
        )
        prev = out
        if i < n - 1:
            offset += durations[i] - FADE_DUR

    inputs = []
    for p in clip_paths:
        inputs.extend(["-i", str(p)])

    run_ffmpeg([
        *inputs, "-filter_complex", ";".join(filters),
        "-map", "[out]",
        "-c:v", "libx264", "-preset", PRESET, "-crf", CRF,
        "-pix_fmt", "yuv420p", str(output),
    ], f"xfade {output.name}")


def create_segment(img_idx: int, image_path: Path, duration: float,
                   preset: str, anim_info: dict | None) -> Path:
    """Create a video segment for one image."""
    segment_path = SEGMENTS_DIR / f"segment_{img_idx:02d}.mp4"

    if segment_path.exists() and segment_path.stat().st_size > 1000:
        return segment_path  # Resume

    if anim_info is None:
        # Pure Ken Burns
        create_zoompan_clip(image_path, duration, preset, segment_path)
        return segment_path

    if duration <= ANIM_DUR + 4:
        # Short segment — just trim the animation
        anim_path = VISUALS_DIR / anim_info["file"]
        prepare_anim_clip(anim_path, duration, segment_path)
        return segment_path

    # Animated segment: interleave stills and animation with xfade
    anim_path = VISUALS_DIR / anim_info["file"]
    insertions = calculate_insertions(duration, anim_info["loopable"])

    # Prepare the animation clip (scaled/formatted)
    anim_clip = SEGMENTS_DIR / f"_anim_{img_idx:02d}.mp4"
    prepare_anim_clip(anim_path, ANIM_DUR, anim_clip)

    # Calculate sub-clip durations accounting for xfade overlaps
    n_fades = 2 * len(insertions)  # one in + one out per insertion
    n_stills = len(insertions) + 1
    extra_per_still = (n_fades * FADE_DUR) / n_stills

    # Build sub-clips: [still, anim, still, anim, ..., still]
    sub_clips: list[Path] = []
    current = 0.0

    for i, t in enumerate(insertions):
        # Still portion before this animation
        still_dur = (t - current) + extra_per_still
        if still_dur >= 2.0:
            p = SEGMENTS_DIR / f"_still_{img_idx:02d}_{len(sub_clips):02d}.mp4"
            create_zoompan_clip(image_path, still_dur, preset, p)
            sub_clips.append(p)
        # Animation
        sub_clips.append(anim_clip)
        current = t + ANIM_DUR

    # Final still portion
    remaining = (duration - current) + extra_per_still
    if remaining >= 2.0:
        p = SEGMENTS_DIR / f"_still_{img_idx:02d}_{len(sub_clips):02d}.mp4"
        create_zoompan_clip(image_path, remaining, preset, p)
        sub_clips.append(p)

    # Join with xfade
    chain_xfade(sub_clips, segment_path)

    # Clean up temp clips
    for p in sub_clips:
        if p != anim_clip:
            p.unlink(missing_ok=True)
    anim_clip.unlink(missing_ok=True)

    return segment_path


# ─── Timeline calculation ────────────────────────────────────────────────────

def calculate_timeline(chapters: list[dict]) -> list[tuple[int, float, float]]:
    """Return [(image_index, start_time, duration), ...] from chapter data."""
    timeline = []
    for ch_idx, chapter in enumerate(chapters):
        ch_start = float(chapter["start_time"])
        ch_end = float(chapter["end_time"])
        ch_dur = ch_end - ch_start
        images = CHAPTER_IMAGES[ch_idx]
        per_image = ch_dur / len(images)
        for i, img_idx in enumerate(images):
            start = ch_start + i * per_image
            timeline.append((img_idx, start, per_image))
    return timeline


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    confirmed = "--confirm" in sys.argv

    # Load manifest for image filenames
    manifest = json.loads((VISUALS_DIR / "manifest.json").read_text())
    global IMAGE_FILES
    IMAGE_FILES = [m["file"] or f"{m['index']:02d}_{m['name']}.png"
                   for m in manifest]

    # Get audio info
    chapters = ffprobe_chapters(AUDIO_FILE)
    audio_dur = ffprobe_duration(AUDIO_FILE)
    timeline = calculate_timeline(chapters)

    # Print plan
    print(f"Audio:    {audio_dur:.1f}s ({audio_dur/60:.0f}m{audio_dur%60:.0f}s)")
    print(f"Segments: {len(timeline)}")
    print(f"Output:   {OUTPUT_FILE}\n")

    total_anim = 0
    for img_idx, start, duration in timeline:
        anim = ANIMATIONS.get(img_idx)
        preset = KB_PRESETS[img_idx % len(KB_PRESETS)]
        mm, ss = divmod(int(start), 60)

        if anim:
            ins = calculate_insertions(duration, anim["loopable"])
            n = len(ins)
            total_anim += n * ANIM_DUR
            anim_str = f" ★ anim ×{n}"
        else:
            anim_str = ""

        seg_path = SEGMENTS_DIR / f"segment_{img_idx:02d}.mp4"
        done = seg_path.exists() and seg_path.stat().st_size > 1000
        status = "DONE" if done else "    "

        print(f"  {img_idx:2d}. [{status}] {mm:02d}:{ss:02d}  "
              f"{duration:5.1f}s  {preset:<10s} "
              f"{IMAGE_FILES[img_idx]}{anim_str}")

    print(f"\n  Animation coverage: {total_anim:.0f}s of {audio_dur:.0f}s "
          f"({total_anim/audio_dur*100:.1f}%)")

    if not confirmed:
        print(f"\n  uv run assemble_video.py --confirm")
        sys.exit(0)

    # ── Build segments ──
    SEGMENTS_DIR.mkdir(exist_ok=True)
    print(f"\nBuilding {len(timeline)} segments...\n")
    t0 = time_mod.time()

    for img_idx, start, duration in timeline:
        image_path = VISUALS_DIR / IMAGE_FILES[img_idx]
        preset = KB_PRESETS[img_idx % len(KB_PRESETS)]
        anim = ANIMATIONS.get(img_idx)

        seg_path = SEGMENTS_DIR / f"segment_{img_idx:02d}.mp4"
        if seg_path.exists() and seg_path.stat().st_size > 1000:
            print(f"  [{img_idx:2d}/29] {IMAGE_FILES[img_idx]} — SKIP (exists)")
            continue

        label = "animated" if anim else preset
        print(f"  [{img_idx:2d}/29] {IMAGE_FILES[img_idx]} ({label}, "
              f"{duration:.0f}s)...", end="", flush=True)

        seg_t0 = time_mod.time()
        create_segment(img_idx, image_path, duration, preset, anim)
        elapsed = time_mod.time() - seg_t0
        size_mb = seg_path.stat().st_size / (1024 * 1024)
        print(f" ✓ {size_mb:.1f}MB ({elapsed:.0f}s)")

    # ── Concatenate segments ──
    print("\nConcatenating segments...")
    filelist = SEGMENTS_DIR / "filelist.txt"
    lines = []
    for img_idx, _, _ in timeline:
        seg = SEGMENTS_DIR / f"segment_{img_idx:02d}.mp4"
        lines.append(f"file '{seg}'\n")
    filelist.write_text("".join(lines))

    concat_tmp = SEGMENTS_DIR / "concat_tmp.mp4"
    run_ffmpeg([
        "-f", "concat", "-safe", "0", "-i", str(filelist),
        "-c", "copy", str(concat_tmp),
    ], "concat")

    # ── Write chapter metadata ──
    meta_path = SEGMENTS_DIR / "ffmetadata.txt"
    meta_lines = [";FFMETADATA1",
                  "title=The Salon on the Rue Saint-Honoré", ""]
    for chapter in chapters:
        start_ms = int(float(chapter["start_time"]) * 1000)
        end_ms = int(float(chapter["end_time"]) * 1000)
        title = chapter["tags"]["title"]
        meta_lines.extend([
            "[CHAPTER]", "TIMEBASE=1/1000",
            f"START={start_ms}", f"END={end_ms}",
            f"title={title}", "",
        ])
    meta_path.write_text("\n".join(meta_lines))

    # ── Mux video + audio + chapters ──
    print("Muxing audio and chapters...")
    run_ffmpeg([
        "-i", str(concat_tmp), "-i", str(AUDIO_FILE),
        "-i", str(meta_path),
        "-map", "0:v", "-map", "1:a", "-map_metadata", "2",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        str(OUTPUT_FILE),
    ], "mux")

    # ── Clean up ──
    concat_tmp.unlink(missing_ok=True)

    total_time = time_mod.time() - t0
    size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)
    print(f"\n✓ Output: {OUTPUT_FILE}")
    print(f"  Size: {size_mb:.0f} MB")
    print(f"  Duration: {audio_dur/60:.0f}m{audio_dur%60:.0f}s")
    print(f"  Build time: {total_time/60:.0f}m{total_time%60:.0f}s")
    print(f"\nSegments kept in {SEGMENTS_DIR}/ for incremental rebuilds.")
    print("Done!")


if __name__ == "__main__":
    main()
