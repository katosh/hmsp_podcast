#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
"""Narrate story2_clean.txt using ElevenLabs TTS API, splitting at paragraph boundaries.

Features:
  - Resumes from existing chunks (skips already-narrated segments)
  - Pre-flight quota check with confirmation gate
  - Outputs a CONFIRM_REQUIRED / CONFIRMED protocol so a Claude Code agent
    can relay the decision to the user before credits are spent
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from elevenlabs import ElevenLabs

VOICE_ID = "lfBVYbXnblkOddWFfEIg"
API_KEY = os.environ.get("ELEVEN_LABS_API_KEY", "")
INPUT_FILE = Path("/Users/dotto/Projects/english/story2_clean.txt")
OUTPUT_FILE = Path("/Users/dotto/Projects/english/story2_narration.mp3")
CHUNK_DIR = Path("/Users/dotto/Projects/english/narration_chunks")
MAX_CHARS = 4500


def split_at_paragraphs(text: str, max_chars: int) -> list[str]:
    """Split text into chunks at paragraph boundaries (double newlines only)."""
    paragraphs = text.split("\n\n")
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        candidate = (current + "\n\n" + para).strip() if current else para
        if len(candidate) > max_chars and current:
            chunks.append(current)
            current = para
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


def get_quota(client: ElevenLabs) -> tuple[int, int, int]:
    """Return (used, limit, remaining) character counts."""
    sub = client.user.subscription.get()
    used = sub.character_count
    limit = sub.character_limit
    return used, limit, limit - used


def chunk_mp3_path(index: int) -> Path:
    return CHUNK_DIR / f"chunk_{index:03d}.mp3"


def main():
    if not API_KEY:
        print("Error: ELEVEN_LABS_API_KEY not set")
        sys.exit(1)

    # Accept --confirm flag to skip the interactive gate
    confirmed = "--confirm" in sys.argv

    text = INPUT_FILE.read_text()
    chunks = split_at_paragraphs(text, MAX_CHARS)

    # Determine which chunks already exist on disk
    CHUNK_DIR.mkdir(exist_ok=True)
    pending: list[int] = []
    existing: list[int] = []
    for i in range(len(chunks)):
        mp3 = chunk_mp3_path(i)
        if mp3.exists() and mp3.stat().st_size > 1000:  # sanity: >1 KB
            existing.append(i)
        else:
            pending.append(i)

    chars_needed = sum(len(chunks[i]) for i in pending)
    total_chars = sum(len(c) for c in chunks)

    print(f"Story: {total_chars:,} chars across {len(chunks)} chunks")
    for i, chunk in enumerate(chunks):
        status = "DONE" if i in existing else "pending"
        print(f"  Chunk {i + 1}: {len(chunk):,} chars [{status}]")

    if not pending:
        print("\nAll chunks already narrated. Concatenating...")
    else:
        # --- Quota pre-flight check ---
        client = ElevenLabs(api_key=API_KEY)
        used, limit, remaining = get_quota(client)

        print(f"\n--- ElevenLabs Quota ---")
        print(f"  Used:      {used:,} / {limit:,}")
        print(f"  Remaining: {remaining:,}")
        print(f"  Required:  {chars_needed:,} ({len(pending)} chunks)")

        if chars_needed > remaining:
            print(f"\n  INSUFFICIENT CREDITS: need {chars_needed:,} but only {remaining:,} available.")
            print(f"  Shortfall: {chars_needed - remaining:,} credits.")
            sys.exit(1)

        # --- Confirmation gate ---
        if not confirmed:
            print(f"\nCONFIRM_REQUIRED: This will consume {chars_needed:,} of {remaining:,} "
                  f"remaining credits ({chars_needed / remaining * 100:.0f}% of remaining quota). "
                  f"Re-run with --confirm to proceed.")
            print(f"AGENT_INSTRUCTION: Ask the user to confirm spending {chars_needed:,} ElevenLabs "
                  f"credits ({remaining:,} remaining after). Then re-run this script with --confirm.")
            sys.exit(2)

        # --- Narrate pending chunks ---
        print(f"\nNarrating {len(pending)} chunks ({chars_needed:,} chars)...")

        for i in pending:
            mp3 = chunk_mp3_path(i)
            print(f"\n  Chunk {i + 1}/{len(chunks)} ({len(chunks[i]):,} chars)...", flush=True)

            audio = client.text_to_speech.convert(
                voice_id=VOICE_ID,
                text=chunks[i],
                model_id="eleven_multilingual_v2",
                output_format="mp3_44100_128",
                voice_settings={
                    "stability": 0.6,
                    "similarity_boost": 0.75,
                },
            )

            with open(mp3, "wb") as f:
                for audio_bytes in audio:
                    f.write(audio_bytes)

            size = mp3.stat().st_size
            print(f"    Saved: {size:,} bytes")

    # --- Concatenate all chunks ---
    all_mp3s = [chunk_mp3_path(i) for i in range(len(chunks))]
    missing = [p for p in all_mp3s if not p.exists()]
    if missing:
        print(f"\nError: missing chunk files: {[str(p) for p in missing]}")
        sys.exit(1)

    filelist = CHUNK_DIR / "filelist.txt"
    filelist.write_text("".join(f"file '{p}'\n" for p in all_mp3s))

    print(f"\nConcatenating {len(all_mp3s)} audio files...")
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(filelist), "-c", "copy", str(OUTPUT_FILE),
        ],
        capture_output=True,
        check=True,
    )

    size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)
    print(f"\nOutput: {OUTPUT_FILE} ({size_mb:.1f} MB)")
    print("Done!")


if __name__ == "__main__":
    main()
