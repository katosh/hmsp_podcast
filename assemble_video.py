#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Assemble the final YouTube video from illustrations + audiobook.

Loads chapter_images and animations from {story_dir}/config.json["video"].
Audio from {story_dir}/narration/narration.m4b. Visuals from
{story_dir}/visuals/.

Usage:
  uv run assemble_video.py stories/salon              # dry-run
  uv run assemble_video.py stories/salon --confirm    # build the video

Requires: ffmpeg, ffprobe in PATH
"""

import json
import re
import shutil
import subprocess
import sys
import time as time_mod
from pathlib import Path

FPS = 24
WIDTH, HEIGHT = 1280, 720
FADE_DUR = 1.5
ANIM_DUR = 8.0
CRF = "18"
PRESET = "fast"
KB_PRESETS = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
KB_QUIZ_PRESETS = ["zoom_in", "zoom_out"]  # gentle motion for text readability
UPSCALE_W = 5120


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
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"    ffmpeg error{' (' + desc + ')' if desc else ''}:")
        print(f"    {r.stderr[:500]}")
        raise RuntimeError(f"ffmpeg failed: {desc}")


def zoompan_filter(duration: float, preset: str,
                   zoom_range: float = 0.15) -> str:
    frames = int(duration * FPS)
    if preset == "zoom_in":
        z = f"'1.0+{zoom_range}*(on/{frames})'"
        x = "'(iw-ow/zoom)/2'"
        y = "'(ih-oh/zoom)/2'"
    elif preset == "zoom_out":
        z = f"'{1.0 + zoom_range}-{zoom_range}*(on/{frames})'"
        x = "'(iw-ow/zoom)/2'"
        y = "'(ih-oh/zoom)/2'"
    elif preset == "pan_right":
        z = f"'{1.0 + zoom_range}'"
        x = f"'(iw-ow/zoom)*(on/{frames})'"
        y = "'(ih-oh/zoom)/2'"
    else:
        z = f"'{1.0 + zoom_range}'"
        x = f"'(iw-ow/zoom)*(1-on/{frames})'"
        y = "'(ih-oh/zoom)/2'"
    return f"zoompan=z={z}:x={x}:y={y}:d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}"


def create_zoompan_clip(image_path, duration, preset, output,
                        zoom_range: float = 0.15):
    zp = zoompan_filter(duration, preset, zoom_range)
    run_ffmpeg([
        "-i", str(image_path),
        "-vf", f"scale={UPSCALE_W}:-1,{zp}",
        "-c:v", "libx264", "-preset", PRESET, "-crf", CRF,
        "-pix_fmt", "yuv420p", str(output),
    ], f"zoompan {output.name}")


def prepare_anim_clip(anim_path, duration, output):
    run_ffmpeg([
        "-i", str(anim_path),
        "-vf", f"scale={WIDTH}:{HEIGHT},fps={FPS}",
        "-c:v", "libx264", "-preset", PRESET, "-crf", CRF,
        "-pix_fmt", "yuv420p", "-t", str(duration),
        str(output),
    ], f"prep anim {output.name}")


def calculate_insertions(duration, loopable):
    if duration <= ANIM_DUR + 4:
        return [0]
    if not loopable:
        return [duration * 0.4]
    insertions = []
    first = max(10.0, duration * 0.25)
    insertions.append(first)
    t = first + ANIM_DUR + 30.0
    while t + ANIM_DUR < duration - 8:
        insertions.append(t)
        t += ANIM_DUR + 30.0
    return insertions


def chain_xfade(clip_paths, output):
    if len(clip_paths) == 1:
        shutil.copy(clip_paths[0], output)
        return
    durations = [ffprobe_duration(p) for p in clip_paths]
    n = len(clip_paths)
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


def create_segment(img_idx, image_path, duration, preset, anim_info,
                   visuals_dir, segments_dir, zoom_range: float = 0.15):
    segment_path = segments_dir / f"segment_{img_idx:02d}.mp4"
    if segment_path.exists() and segment_path.stat().st_size > 1000:
        return segment_path

    if anim_info is None:
        create_zoompan_clip(image_path, duration, preset, segment_path,
                            zoom_range)
        return segment_path

    if duration <= ANIM_DUR + 4:
        anim_path = visuals_dir / anim_info["file"]
        prepare_anim_clip(anim_path, duration, segment_path)
        return segment_path

    anim_path = visuals_dir / anim_info["file"]
    insertions = calculate_insertions(duration, anim_info["loopable"])
    anim_clip = segments_dir / f"_anim_{img_idx:02d}.mp4"
    prepare_anim_clip(anim_path, ANIM_DUR, anim_clip)
    n_fades = 2 * len(insertions)
    n_stills = len(insertions) + 1
    extra_per_still = (n_fades * FADE_DUR) / n_stills
    sub_clips: list[Path] = []
    current = 0.0

    for i, t in enumerate(insertions):
        still_dur = (t - current) + extra_per_still
        if still_dur >= 2.0:
            p = segments_dir / f"_still_{img_idx:02d}_{len(sub_clips):02d}.mp4"
            create_zoompan_clip(image_path, still_dur, preset, p, zoom_range)
            sub_clips.append(p)
        sub_clips.append(anim_clip)
        current = t + ANIM_DUR

    remaining = (duration - current) + extra_per_still
    if remaining >= 2.0:
        p = segments_dir / f"_still_{img_idx:02d}_{len(sub_clips):02d}.mp4"
        create_zoompan_clip(image_path, remaining, preset, p, zoom_range)
        sub_clips.append(p)

    chain_xfade(sub_clips, segment_path)

    for p in sub_clips:
        if p != anim_clip:
            p.unlink(missing_ok=True)
    anim_clip.unlink(missing_ok=True)

    return segment_path


def parse_manifest_timestamps(manifest: list[dict]) -> dict[int, float]:
    """Extract {image_index: start_seconds} from manifest timestamp fields."""
    timestamps = {}
    for entry in manifest:
        ts = entry.get("timestamp")
        if ts:
            parts = ts.split(":")
            timestamps[entry["index"]] = int(parts[0]) * 60 + int(parts[1])
    return timestamps


def parse_srt(srt_path: Path) -> list[tuple[float, str]]:
    """Parse SRT file into list of (start_seconds, text) cues."""
    text = srt_path.read_text()
    cues = []
    for block in re.split(r'\n\n+', text.strip()):
        lines = block.strip().split('\n')
        if len(lines) < 3:
            continue
        ts_match = re.match(r'(\d+):(\d+):(\d+),(\d+)\s*-->', lines[1])
        if not ts_match:
            continue
        h, m, s, ms = ts_match.groups()
        start = int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
        content = ' '.join(lines[2:]).lower()
        cues.append((start, content))
    return cues


def parse_srt_quiz_timestamps(srt_path: Path, quiz_cfg: list[dict],
                               quiz_start_idx: int, qa_start_idx: int,
                               chapter_start: float,
                               chapter_end: float) -> dict[int, float]:
    """Find quiz word timestamps from SRT, return {img_index: start_seconds}."""
    cues = parse_srt(srt_path)
    timestamps = {}

    # Cover card starts at chapter start
    if qa_start_idx > quiz_start_idx:
        timestamps[quiz_start_idx] = chapter_start

    # Find each word's first mention after chapter_start
    word_starts: list[float | None] = []
    for q in quiz_cfg:
        word = q["word"].lower()
        found = None
        for cue_start, text in cues:
            if cue_start >= chapter_start and word in text:
                found = cue_start
                break
        word_starts.append(found)

    # Build Q/A timestamps
    for i, ws in enumerate(word_starts):
        if ws is None:
            continue
        q_idx = qa_start_idx + 2 * i
        a_idx = qa_start_idx + 2 * i + 1

        # Q card starts at word timestamp
        timestamps[q_idx] = ws

        # A card starts at midpoint to next word (or chapter end)
        if i + 1 < len(word_starts) and word_starts[i + 1] is not None:
            next_start = word_starts[i + 1]
        else:
            next_start = chapter_end
        timestamps[a_idx] = (ws + next_start) / 2

    return timestamps


def calculate_timeline(chapters, chapter_images,
                       image_timestamps: dict[int, float] | None = None):
    timeline = []
    for ch_idx, chapter in enumerate(chapters):
        ch_start = float(chapter["start_time"])
        ch_end = float(chapter["end_time"])
        images = chapter_images[ch_idx]

        # Check how many images in this chapter have timestamps
        stamped = ([i for i in images if i in image_timestamps]
                   if image_timestamps else [])

        if len(stamped) >= 2:
            # Use timestamp-based timing
            for j, img_idx in enumerate(images):
                start = (ch_start if j == 0
                         else image_timestamps.get(img_idx, ch_start))
                if j < len(images) - 1:
                    next_idx = images[j + 1]
                    next_start = image_timestamps.get(next_idx, ch_end)
                    duration = next_start - start
                else:
                    duration = ch_end - start
                timeline.append((img_idx, start, duration))
        else:
            # Fall back to equal division
            ch_dur = ch_end - ch_start
            per_image = ch_dur / len(images)
            for j, img_idx in enumerate(images):
                start = ch_start + j * per_image
                timeline.append((img_idx, start, per_image))
    return timeline


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    confirmed = "--confirm" in flags

    if not args:
        print("Usage: uv run assemble_video.py stories/{story} [--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    config = json.loads((story_dir / "config.json").read_text())
    video_cfg = config.get("video")
    if not video_cfg:
        print(f"Error: no video config in {story_dir}/config.json")
        sys.exit(1)

    chapter_images = video_cfg["chapter_images"]
    animations = {int(k): v for k, v in video_cfg["animations"].items()}

    visuals_dir = story_dir / "visuals"
    audio_file = story_dir / "narration" / "narration.m4b"
    output_file = visuals_dir / f"{story_dir.name}_final.mp4"
    segments_dir = visuals_dir / "segments"

    manifest = json.loads((visuals_dir / "manifest.json").read_text())
    image_files = {m["index"]: m["file"] or f"{m['index']:02d}_{m['name']}.png"
                   for m in manifest}

    # Build quiz card image paths (indices after manifest)
    quiz_cfg = video_cfg.get("quiz", [])
    quiz_indices: set[int] = set()
    quiz_dir = visuals_dir / "quiz"
    manifest_max = max(image_files.keys()) if image_files else -1
    quiz_start = manifest_max + 1

    # Reserve first quiz index for cover card if it exists
    if (quiz_dir / "cover.png").exists():
        image_files[quiz_start] = "quiz/cover.png"
        quiz_indices.add(quiz_start)
        qa_start = quiz_start + 1
    else:
        qa_start = quiz_start

    for i, q in enumerate(quiz_cfg):
        q_idx = qa_start + 2 * i
        a_idx = qa_start + 2 * i + 1
        image_files[q_idx] = f"quiz/q_{i:02d}_{q['word']}.png"
        image_files[a_idx] = f"quiz/a_{i:02d}_{q['word']}.png"
        quiz_indices.add(q_idx)
        quiz_indices.add(a_idx)

    chapters = ffprobe_chapters(audio_file)
    audio_dur = ffprobe_duration(audio_file)

    # Build timestamp map: manifest timestamps + SRT quiz timestamps
    image_timestamps = parse_manifest_timestamps(manifest)
    srt_path = story_dir / "narration" / "subtitles.srt"
    if quiz_cfg and srt_path.exists():
        quiz_ch_idx = None
        for ch_idx, images in enumerate(chapter_images):
            if any(i in quiz_indices for i in images):
                quiz_ch_idx = ch_idx
                break
        if quiz_ch_idx is not None:
            ch = chapters[quiz_ch_idx]
            quiz_ts = parse_srt_quiz_timestamps(
                srt_path, quiz_cfg, quiz_start, qa_start,
                float(ch["start_time"]), float(ch["end_time"]))
            image_timestamps.update(quiz_ts)

    timeline = calculate_timeline(chapters, chapter_images, image_timestamps)
    title = config.get("title", story_dir.name)
    max_idx = max(idx for idx, _, _ in timeline)

    print(f"Audio:    {audio_dur:.1f}s ({audio_dur/60:.0f}m{audio_dur%60:.0f}s)")
    print(f"Segments: {len(timeline)}")
    if quiz_indices:
        print(f"Quiz:     {len(quiz_cfg)} questions, "
              f"{len(quiz_indices)} cards")
    print(f"Output:   {output_file}\n")

    total_anim = 0
    for img_idx, start, duration in timeline:
        is_quiz = img_idx in quiz_indices
        anim = animations.get(img_idx)
        if is_quiz:
            preset = KB_QUIZ_PRESETS[img_idx % len(KB_QUIZ_PRESETS)]
        else:
            preset = KB_PRESETS[img_idx % len(KB_PRESETS)]
        mm, ss = divmod(int(start), 60)
        if anim:
            ins = calculate_insertions(duration, anim["loopable"])
            total_anim += len(ins) * ANIM_DUR
            anim_str = f" \u2605 anim \u00d7{len(ins)}"
        else:
            anim_str = ""
        tag = " [quiz]" if is_quiz else ""
        seg_path = segments_dir / f"segment_{img_idx:02d}.mp4"
        done = seg_path.exists() and seg_path.stat().st_size > 1000
        status = "DONE" if done else "    "
        fname = Path(image_files[img_idx]).name
        print(f"  {img_idx:2d}. [{status}] {mm:02d}:{ss:02d}  "
              f"{duration:5.1f}s  {preset:<10s} "
              f"{fname}{anim_str}{tag}")

    print(f"\n  Animation coverage: {total_anim:.0f}s of {audio_dur:.0f}s "
          f"({total_anim/audio_dur*100:.1f}%)")

    if not confirmed:
        print(f"\n  uv run assemble_video.py {story_dir} --confirm")
        sys.exit(0)

    segments_dir.mkdir(exist_ok=True)
    print(f"\nBuilding {len(timeline)} segments...\n")
    t0 = time_mod.time()

    for img_idx, start, duration in timeline:
        is_quiz = img_idx in quiz_indices
        # Quiz card paths are absolute; scene images are relative to visuals_dir
        img_file = image_files[img_idx]
        image_path = (Path(img_file) if Path(img_file).is_absolute()
                      else visuals_dir / img_file)
        if is_quiz:
            preset = KB_QUIZ_PRESETS[img_idx % len(KB_QUIZ_PRESETS)]
            zoom_range = 0.05
        else:
            preset = KB_PRESETS[img_idx % len(KB_PRESETS)]
            zoom_range = 0.15
        anim = animations.get(img_idx)
        seg_path = segments_dir / f"segment_{img_idx:02d}.mp4"

        if seg_path.exists() and seg_path.stat().st_size > 1000:
            print(f"  [{img_idx:2d}/{max_idx}] "
                  f"{image_path.name} \u2014 SKIP (exists)")
            continue

        label = "animated" if anim else preset
        if is_quiz:
            label = f"quiz-{preset}"
        print(f"  [{img_idx:2d}/{max_idx}] {image_path.name} ({label}, "
              f"{duration:.0f}s)...", end="", flush=True)

        seg_t0 = time_mod.time()
        create_segment(img_idx, image_path, duration, preset, anim,
                       visuals_dir, segments_dir, zoom_range)
        elapsed = time_mod.time() - seg_t0
        size_mb = seg_path.stat().st_size / (1024 * 1024)
        print(f" \u2713 {size_mb:.1f}MB ({elapsed:.0f}s)")

    # Concatenate segments
    print("\nConcatenating segments...")
    filelist = segments_dir / "filelist.txt"
    lines = []
    for img_idx, _, _ in timeline:
        lines.append(f"file 'segment_{img_idx:02d}.mp4'\n")
    filelist.write_text("".join(lines))

    concat_tmp = segments_dir / "concat_tmp.mp4"
    run_ffmpeg([
        "-f", "concat", "-safe", "0", "-i", str(filelist),
        "-c", "copy", str(concat_tmp),
    ], "concat")

    # Write chapter metadata
    meta_path = segments_dir / "ffmetadata.txt"
    meta_lines = [";FFMETADATA1", f"title={title}", ""]
    for chapter in chapters:
        start_ms = int(float(chapter["start_time"]) * 1000)
        end_ms = int(float(chapter["end_time"]) * 1000)
        ch_title = chapter["tags"]["title"]
        meta_lines.extend([
            "[CHAPTER]", "TIMEBASE=1/1000",
            f"START={start_ms}", f"END={end_ms}",
            f"title={ch_title}", "",
        ])
    meta_path.write_text("\n".join(meta_lines))

    # Mux video + audio + chapters
    print("Muxing audio and chapters...")
    run_ffmpeg([
        "-i", str(concat_tmp), "-i", str(audio_file),
        "-i", str(meta_path),
        "-map", "0:v", "-map", "1:a", "-map_metadata", "2",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        str(output_file),
    ], "mux")

    concat_tmp.unlink(missing_ok=True)

    total_time = time_mod.time() - t0
    size_mb = output_file.stat().st_size / (1024 * 1024)
    print(f"\n\u2713 Output: {output_file}")
    print(f"  Size: {size_mb:.0f} MB")
    print(f"  Duration: {audio_dur/60:.0f}m{audio_dur%60:.0f}s")
    print(f"  Build time: {total_time/60:.0f}m{total_time%60:.0f}s")
    print(f"\nSegments kept in {segments_dir}/ for incremental rebuilds.")
    print("Done!")


if __name__ == "__main__":
    main()
