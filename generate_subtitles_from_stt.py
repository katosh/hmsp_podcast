#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Generate SRT subtitles from STT data with silence-adjusted timestamps.

Uses the cached stt.json, applies silence offsets from chapters_adjusted.json,
and aligns against the clean text. Designed for stories where the narration
existed before the annotated source file (no chunk-level alignment data).

Usage:
  uv run generate_subtitles_from_stt.py stories/palimpsest
"""

import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

MAX_CUE_CHARS = 80
MAX_CUE_WORDS = 12
MAX_CUE_SECS = 7.0


def get_chapters_from_m4b(m4b_path: Path) -> list[dict]:
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_chapters", str(m4b_path)],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(result.stdout)
    return [{
        "title": ch["tags"]["title"],
        "start": float(ch["start_time"]),
        "end": float(ch["end_time"]),
    } for ch in data["chapters"]]


def apply_silence_offsets(stt_words: list[dict],
                          original_chapters: list[dict],
                          adjusted_chapters: list[dict]) -> list[dict]:
    """Shift STT timestamps to account for inserted silence."""
    # Build offset map: for each original chapter boundary, compute
    # the cumulative offset at that point
    boundaries = []
    for orig, adj in zip(original_chapters, adjusted_chapters):
        offset = adj["start"] - orig["start"]
        boundaries.append((orig["start"], offset))

    adjusted = []
    for w in stt_words:
        if not w["text"].strip():
            continue
        # Find which chapter this word falls in
        offset = 0.0
        for bound_start, bound_offset in reversed(boundaries):
            if w["start"] >= bound_start - 0.5:
                offset = bound_offset
                break
        adjusted.append({
            "text": w["text"].strip(),
            "start": w["start"] + offset,
            "end": w["end"] + offset,
        })
    return adjusted


def split_text_by_chapters(text: str) -> list[tuple[str, str, int]]:
    """Split clean text into chapters. Handles 'Part One.' and 'Part I:' formats."""
    parts = []
    sections = re.split(r"\n\n+", text.strip())
    current_label = "Title"
    current_text = []
    header_words = 0

    # Match various chapter header formats
    header_re = re.compile(
        r"^Part\s+("
        r"[IVXLC]+|"  # Roman: Part I, Part IX
        r"One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten"  # Spelled out
        r")[.:]\s*(.*)",
        re.IGNORECASE,
    )

    for section in sections:
        section = section.strip()
        if not section:
            continue
        match = header_re.match(section)
        if match:
            if current_text:
                parts.append((current_label, " ".join(current_text), header_words))
            num = match.group(1)
            current_label = f"Part {num}"
            header_text = section
            header_words = len(header_text.split())
            current_text = [header_text]
        else:
            if not current_text:
                header_words = len(section.split())
            current_text.append(section)

    if current_text:
        parts.append((current_label, " ".join(current_text), header_words))

    return parts


def normalize(w: str) -> str:
    return re.sub(r"[^\w']", "", w.lower().replace("\u2019", "'"))


def attach_emdashes(tokens: list[str]) -> list[str]:
    result = []
    for token in tokens:
        if token in ("\u2014", "\u2013", "--") and result:
            result[-1] += " " + token
        else:
            result.append(token)
    return result


def align_chapter(stt_words: list[dict], orig_text: str) -> tuple[list[dict], int]:
    orig_tokens = attach_emdashes(orig_text.split())
    if not stt_words or not orig_tokens:
        return [], 0

    stt_norm = [normalize(w["text"]) for w in stt_words]
    orig_norm = [normalize(w) for w in orig_tokens]

    stt_filtered = [(i, n) for i, n in enumerate(stt_norm) if n]
    stt_indices = [i for i, _ in stt_filtered]
    stt_norm_filtered = [n for _, n in stt_filtered]

    orig_filtered = [(i, n) for i, n in enumerate(orig_norm) if n]
    orig_indices = [i for i, _ in orig_filtered]
    orig_norm_filtered = [n for _, n in orig_filtered]

    matcher = difflib.SequenceMatcher(
        None, stt_norm_filtered, orig_norm_filtered, autojunk=False
    )

    corrected: list[dict] = []
    mismatches = 0

    for op, s1, s2, o1, o2 in matcher.get_opcodes():
        if op == "equal":
            for si_idx, oi_idx in zip(range(s1, s2), range(o1, o2)):
                si = stt_indices[si_idx]
                oi = orig_indices[oi_idx]
                corrected.append({
                    "text": orig_tokens[oi],
                    "start": stt_words[si]["start"],
                    "end": stt_words[si]["end"],
                })
        elif op == "replace":
            mismatches += (o2 - o1)
            si_start = stt_indices[s1]
            si_end = stt_indices[s2 - 1]
            t_start = stt_words[si_start]["start"]
            t_end = stt_words[si_end]["end"]
            span = max(t_end - t_start, 0.01)
            n = o2 - o1
            for j in range(n):
                oi = orig_indices[o1 + j]
                corrected.append({
                    "text": orig_tokens[oi],
                    "start": t_start + span * (j / n),
                    "end": t_start + span * ((j + 1) / n),
                })
        elif op == "insert":
            mismatches += (o2 - o1)
            if corrected:
                t_base = corrected[-1]["end"]
            elif s1 < len(stt_indices):
                t_base = stt_words[stt_indices[s1]]["start"]
            else:
                t_base = 0.0
            for j in range(o2 - o1):
                oi = orig_indices[o1 + j]
                corrected.append({
                    "text": orig_tokens[oi],
                    "start": t_base + j * 0.3,
                    "end": t_base + (j + 1) * 0.3,
                })

    return corrected, mismatches


def align_all(stt_words, chapters, original_text):
    """Align STT words to original text, chapter by chapter."""
    orig_parts = split_text_by_chapters(original_text)
    all_corrected: list[dict] = []
    total_mismatches = 0
    total_words = 0

    for i, (chapter, orig_part) in enumerate(zip(chapters, orig_parts)):
        ch_start = chapter["start"]
        ch_end = chapter["end"]
        label = chapter["title"]
        orig_label, orig_text, header_words = orig_part

        ch_stt = [w for w in stt_words
                  if w["start"] >= ch_start - 0.5 and w["start"] < ch_end + 0.5]

        print(f"  {label:40s}  STT:{len(ch_stt):5d}  "
              f"Orig:{len(orig_text.split()):5d}", end="", flush=True)

        corrected, mismatches = align_chapter(ch_stt, orig_text)

        if corrected:
            corrected[0]["force_break"] = True
            if header_words < len(corrected):
                corrected[header_words]["force_break"] = True

        all_corrected.extend(corrected)
        total_mismatches += mismatches
        total_words += len(orig_text.split())

        pct = mismatches / max(len(orig_text.split()), 1) * 100
        print(f"  → {len(corrected):5d} words ({pct:.0f}% corrected)")

    print(f"\n  Total: {len(all_corrected)} words, "
          f"{total_mismatches} corrected ({total_mismatches / max(total_words, 1) * 100:.1f}%)")

    return all_corrected


def format_ts(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def group_into_cues(words):
    cues: list[list[dict]] = []
    current: list[dict] = []
    current_chars = 0

    for w in words:
        text = w["text"]
        should_break = False
        if current:
            if w.get("force_break"):
                should_break = True
            else:
                added = len(text) + 1
                duration = w["start"] - current[0]["start"]
                if current_chars + added > MAX_CUE_CHARS:
                    should_break = True
                elif len(current) + 1 > MAX_CUE_WORDS:
                    should_break = True
                elif duration > MAX_CUE_SECS:
                    should_break = True
                elif (current_chars > MAX_CUE_CHARS * 0.4
                      and current[-1]["text"].rstrip()[-1:] in '.!?"'):
                    should_break = True

        if should_break:
            cues.append(current)
            current = []
            current_chars = 0

        current.append(w)
        current_chars += len(text) + (1 if len(current) > 1 else 0)

    if current:
        cues.append(current)

    return cues


def write_srt(cues, path):
    lines: list[str] = []
    for i, cue in enumerate(cues, 1):
        start = format_ts(cue[0]["start"])
        end = format_ts(cue[-1]["end"])
        text = " ".join(w["text"] for w in cue)
        if len(text) > 42:
            mid = len(text) // 2
            left = text.rfind(" ", 0, mid + 10)
            right = text.find(" ", max(0, mid - 10))
            if left > 0 and (right < 0 or (mid - left) <= (right - mid)):
                split = left
            elif right > 0:
                split = right
            else:
                split = -1
            if split > 0:
                text = text[:split] + "\n" + text[split + 1:]
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run generate_subtitles_from_stt.py stories/{story}")
        sys.exit(1)

    story_dir = Path(sys.argv[1])
    narration_dir = story_dir / "narration"

    stt_path = narration_dir / "stt.json"
    m4b_path = narration_dir / "narration.m4b"
    original_chapters_path = narration_dir / "chapters.json"
    adjusted_chapters_path = narration_dir / "chapters_adjusted.json"
    clean_path = story_dir / "clean.txt"
    output_srt = narration_dir / "subtitles.srt"

    for p in [stt_path, m4b_path, original_chapters_path, adjusted_chapters_path, clean_path]:
        if not p.exists():
            print(f"Error: {p} not found")
            sys.exit(1)

    # Load data
    stt_words = json.loads(stt_path.read_text())
    original_chapters = json.loads(original_chapters_path.read_text())
    adjusted_chapters = json.loads(adjusted_chapters_path.read_text())
    m4b_chapters = get_chapters_from_m4b(m4b_path)

    # Read clean text — only use the story portion (before quiz chapter)
    clean_text = clean_path.read_text()
    # Strip quiz chapter (everything after "The End.")
    end_marker = clean_text.find("The End.")
    if end_marker > 0:
        story_text = clean_text[:end_marker + len("The End.")]
    else:
        story_text = clean_text

    print(f"STT words: {len(stt_words)}")
    print(f"M4B chapters: {len(m4b_chapters)}")
    print(f"Story text: {len(story_text)} chars")
    print()

    # Apply silence offsets to STT timestamps
    print("Applying silence offsets to STT timestamps...")
    adjusted_stt = apply_silence_offsets(stt_words, original_chapters, adjusted_chapters)
    print(f"  Adjusted {len(adjusted_stt)} words")
    print()

    # Align per-chapter
    print("Aligning per-chapter with original text...")
    corrected = align_all(adjusted_stt, m4b_chapters, story_text)

    # Group into subtitle cues
    cues = group_into_cues(corrected)

    # Fix overlaps
    fixed = 0
    for i in range(len(cues) - 1):
        cur_end = cues[i][-1]["end"]
        nxt_start = cues[i + 1][0]["start"]
        if cur_end > nxt_start:
            cues[i][-1] = {**cues[i][-1], "end": nxt_start - 0.05}
            fixed += 1
    if fixed:
        print(f"\n  Fixed {fixed} overlapping cue(s)")

    print(f"\n  Cues: {len(cues)}")

    write_srt(cues, output_srt)
    duration = corrected[-1]["end"] if corrected else 0
    size_kb = output_srt.stat().st_size / 1024
    print(f"\n✓ {output_srt.name} ({len(cues)} cues, "
          f"{duration / 60:.0f}m{duration % 60:.0f}s, {size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
