#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Insert silence between chapters in an existing narration MP3.

Reads chapter boundaries from narration/chapters.json, splits the MP3
at each boundary, inserts silence, and concatenates back. Backs up the
original as narration_original.mp3.

Usage:
  uv run insert_chapter_silence.py stories/palimpsest              # dry-run
  uv run insert_chapter_silence.py stories/palimpsest --confirm     # modify
"""

import json
import subprocess
import sys
from pathlib import Path

SILENCE_BETWEEN_CHAPTERS = 3.0  # seconds between chapters
SAMPLE_RATE = 44100


def ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(r.stdout)["format"]["duration"])


def run_ffmpeg(args: list[str], desc: str = ""):
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  ffmpeg error ({desc}): {r.stderr[:500]}")
        raise RuntimeError(f"ffmpeg failed: {desc}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    confirmed = "--confirm" in flags

    if not args:
        print("Usage: uv run insert_chapter_silence.py stories/{story} [--confirm]")
        sys.exit(1)

    story_dir = Path(args[0])
    narration_dir = story_dir / "narration"
    mp3_path = narration_dir / "narration.mp3"
    chapters_path = narration_dir / "chapters.json"
    backup_path = narration_dir / "narration_original.mp3"

    if not mp3_path.exists():
        print(f"Error: {mp3_path} not found")
        sys.exit(1)
    if not chapters_path.exists():
        print(f"Error: {chapters_path} not found (run find_chapter_boundaries.py first)")
        sys.exit(1)

    chapters = json.loads(chapters_path.read_text())
    duration = ffprobe_duration(mp3_path)

    print(f"Source: {mp3_path} ({duration:.1f}s / {duration/60:.1f} min)")
    print(f"Chapters: {len(chapters)}")
    print(f"Silence per boundary: {SILENCE_BETWEEN_CHAPTERS}s")
    print()

    # Compute split points: end of each chapter (except the last)
    split_points = []
    for i, ch in enumerate(chapters):
        if i < len(chapters) - 1:
            split_points.append({
                "time": ch["end"],
                "after_chapter": ch["title"],
                "silence": SILENCE_BETWEEN_CHAPTERS,
            })

    total_silence = sum(sp["silence"] for sp in split_points)
    new_duration = duration + total_silence

    print(f"Split points ({len(split_points)}):")
    for sp in split_points:
        t = sp["time"]
        m, s = int(t // 60), int(t % 60)
        print(f"  {m:02d}:{s:02d}  after {sp['after_chapter']}  "
              f"+{sp['silence']:.1f}s silence")

    print(f"\nOriginal duration: {duration:.1f}s ({duration/60:.1f} min)")
    print(f"Added silence:     {total_silence:.1f}s")
    print(f"New duration:      {new_duration:.1f}s ({new_duration/60:.1f} min)")

    if not confirmed:
        print("\nRe-run with --confirm to apply.")
        sys.exit(0)

    # Backup original
    if not backup_path.exists():
        import shutil
        shutil.copy2(mp3_path, backup_path)
        print(f"\nBacked up original to {backup_path.name}")
    else:
        print(f"\nBackup already exists: {backup_path.name}")

    # Use the backup as source
    source = backup_path

    # Create temporary directory for segments
    tmp_dir = narration_dir / "tmp_silence"
    tmp_dir.mkdir(exist_ok=True)

    # Split into segments
    print("\nSplitting audio at chapter boundaries...")
    all_times = [0.0] + [sp["time"] for sp in split_points] + [duration]
    segments = []

    for i in range(len(all_times) - 1):
        start = all_times[i]
        end = all_times[i + 1]
        seg_path = tmp_dir / f"seg_{i:02d}.mp3"
        run_ffmpeg([
            "-i", str(source),
            "-ss", str(start),
            "-to", str(end),
            "-c", "copy",
            str(seg_path),
        ], f"segment {i}")
        seg_dur = ffprobe_duration(seg_path)
        print(f"  Segment {i}: {start:.2f}s - {end:.2f}s ({seg_dur:.2f}s)")
        segments.append(seg_path)

    # Create silence file
    silence_path = tmp_dir / "silence.mp3"
    run_ffmpeg([
        "-f", "lavfi",
        "-i", f"anullsrc=r={SAMPLE_RATE}:cl=stereo",
        "-t", str(SILENCE_BETWEEN_CHAPTERS),
        "-c:a", "libmp3lame",
        "-b:a", "128k",
        str(silence_path),
    ], "silence generation")
    print(f"\nGenerated {SILENCE_BETWEEN_CHAPTERS}s silence")

    # Build concatenation file list
    filelist = tmp_dir / "filelist.txt"
    entries = []
    for i, seg_path in enumerate(segments):
        entries.append(f"file '{seg_path.resolve()}'")
        if i < len(segments) - 1:  # Add silence between segments
            entries.append(f"file '{silence_path.resolve()}'")

    filelist.write_text("\n".join(entries))

    # Concatenate
    print("Concatenating with silence...")
    concat_path = tmp_dir / "concat.mp3"
    run_ffmpeg([
        "-f", "concat", "-safe", "0",
        "-i", str(filelist),
        "-c", "copy",
        str(concat_path),
    ], "concatenation")

    final_dur = ffprobe_duration(concat_path)
    print(f"  Result: {final_dur:.1f}s ({final_dur/60:.1f} min)")

    # Replace original
    import shutil
    shutil.move(str(concat_path), str(mp3_path))
    print(f"\n✓ Updated {mp3_path.name}")

    # Compute adjusted chapter timestamps
    print("\nAdjusted chapter timestamps:")
    offset = 0.0
    adjusted_chapters = []
    for i, ch in enumerate(chapters):
        adj = {**ch}
        adj["start"] = ch["start"] + offset
        adj["end"] = ch["end"] + offset
        if "header_end" in adj:
            adj["header_end"] = ch["header_end"] + offset
        adjusted_chapters.append(adj)

        start_m = int(adj["start"] // 60)
        start_s = int(adj["start"] % 60)
        print(f"  {start_m:02d}:{start_s:02d}  {ch['title']}")

        # Add silence offset after this chapter (if not last)
        if i < len(chapters) - 1:
            offset += SILENCE_BETWEEN_CHAPTERS

    # Save adjusted chapters
    adj_path = narration_dir / "chapters_adjusted.json"
    adj_path.write_text(json.dumps(adjusted_chapters, indent=2))
    print(f"\nSaved adjusted chapters to {adj_path.name}")

    # Cleanup
    shutil.rmtree(tmp_dir)
    print("Cleaned up temp files.")

    print(f"\nDone! Original preserved as {backup_path.name}")


if __name__ == "__main__":
    main()
