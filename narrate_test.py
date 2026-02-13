#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
"""Quick TTS test — narrate a short test file to verify all features work."""

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from elevenlabs import ElevenLabs
from elevenlabs.types import VoiceSettings as ELVoiceSettings

VOICE_ID = "lfBVYbXnblkOddWFfEIg"
API_KEY = os.environ.get("ELEVEN_LABS_API_KEY", "")
MODEL_ID = "eleven_multilingual_v2"
OUTPUT_FORMAT = "mp3_44100_128"

INPUT_FILE = Path("/Users/dotto/Projects/english/test_narration.txt")
OUTPUT_FILE = Path("/Users/dotto/Projects/english/test_narration.mp3")
CHUNK_DIR = Path("/Users/dotto/Projects/english/narration_chunks_test")

MAX_CHARS = 5000
CONTEXT_CHARS = 200


@dataclass
class VoiceSettings:
    stability: float = 0.48
    similarity_boost: float = 0.75
    style: float = 0.30
    speed: float = 0.92

    def api_voice_settings(self) -> ELVoiceSettings:
        return ELVoiceSettings(
            stability=self.stability,
            similarity_boost=self.similarity_boost,
            style=self.style,
            speed=self.speed,
        )

    def clone(self) -> "VoiceSettings":
        return VoiceSettings(
            stability=self.stability,
            similarity_boost=self.similarity_boost,
            style=self.style,
            speed=self.speed,
        )

    def short(self) -> str:
        return (f"stab={self.stability:.2f} sim={self.similarity_boost:.2f} "
                f"style={self.style:.2f} spd={self.speed:.2f}")


@dataclass
class Chunk:
    index: int
    text: str
    voice: VoiceSettings
    section: str = ""


def parse_annotated_file(raw: str) -> list[Chunk]:
    current_voice = VoiceSettings()
    current_note = ""
    segments: list[tuple[str, VoiceSettings, str]] = []
    buf: list[str] = []

    for line in raw.splitlines():
        stripped = line.strip()

        if stripped.startswith("%% VOICE:"):
            if buf:
                segments.append(("\n".join(buf), current_voice.clone(), current_note))
                buf = []
            for item in stripped.split(":", 1)[1].split(","):
                item = item.strip()
                if "=" in item:
                    k, v = item.split("=", 1)
                    k = k.strip()
                    if hasattr(current_voice, k):
                        setattr(current_voice, k, float(v.strip()))

        elif stripped.startswith("%% NOTE:"):
            current_note = stripped.split(":", 1)[1].strip()

        elif stripped.startswith("%%"):
            continue

        else:
            buf.append(line)

    if buf:
        segments.append(("\n".join(buf), current_voice.clone(), current_note))

    chunks: list[Chunk] = []
    idx = 0
    for seg_text, voice, note in segments:
        text = seg_text.strip()
        if text:
            chunks.append(Chunk(index=idx, text=text, voice=voice, section=note))
            idx += 1

    return chunks


def chunk_mp3_path(index: int) -> Path:
    return CHUNK_DIR / f"chunk_{index:03d}.mp3"


def main():
    if not API_KEY:
        print("Error: ELEVEN_LABS_API_KEY not set")
        sys.exit(1)

    confirmed = "--confirm" in sys.argv

    raw = INPUT_FILE.read_text()
    chunks = parse_annotated_file(raw)

    total_chars = sum(len(c.text) for c in chunks)
    print(f"Test: {total_chars:,} chars across {len(chunks)} chunks\n")

    CHUNK_DIR.mkdir(exist_ok=True)
    pending: list[int] = []
    existing: list[int] = []

    for c in chunks:
        mp3 = chunk_mp3_path(c.index)
        done = mp3.exists() and mp3.stat().st_size > 500
        (existing if done else pending).append(c.index)
        status = "DONE" if done else "pending"
        label = f"  [{c.section}]" if c.section else ""
        print(f"  Chunk {c.index + 1:2d}: {len(c.text):>5,} chars  "
              f"{c.voice.short()}  [{status}]{label}")

    chars_needed = sum(len(chunks[i].text) for i in pending)

    if not pending:
        print("\nAll chunks done. Concatenating...")
    else:
        client = ElevenLabs(api_key=API_KEY)
        sub = client.user.subscription.get()
        remaining = sub.character_limit - sub.character_count

        print(f"\n  Credits needed: {chars_needed:,} / {remaining:,} remaining")

        if not confirmed:
            print(f"\n  Re-run with --confirm to generate audio.")
            sys.exit(2)

        print(f"\nGenerating {len(pending)} chunks...\n")

        for i in pending:
            c = chunks[i]
            mp3 = chunk_mp3_path(c.index)

            prev_text = chunks[i - 1].text[-CONTEXT_CHARS:] if i > 0 else None
            next_text = (chunks[i + 1].text[:CONTEXT_CHARS]
                         if i < len(chunks) - 1 else None)

            label = f" ({c.section})" if c.section else ""
            print(f"  Chunk {i + 1}/{len(chunks)} — "
                  f"{len(c.text):,} chars, speed={c.voice.speed}{label}",
                  flush=True)

            kwargs: dict = dict(
                voice_id=VOICE_ID,
                text=c.text,
                model_id=MODEL_ID,
                output_format=OUTPUT_FORMAT,
                voice_settings=c.voice.api_voice_settings(),
            )

            if prev_text:
                kwargs["previous_text"] = prev_text
            if next_text:
                kwargs["next_text"] = next_text

            audio = client.text_to_speech.convert(**kwargs)

            with open(mp3, "wb") as f:
                for audio_bytes in audio:
                    f.write(audio_bytes)

            size = mp3.stat().st_size
            print(f"    ✓ {size:,} bytes")

    # Concatenate
    all_mp3s = [chunk_mp3_path(i) for i in range(len(chunks))]
    missing = [p for p in all_mp3s if not p.exists()]
    if missing:
        print(f"\nError: missing chunk files: {[str(p) for p in missing]}")
        sys.exit(1)

    filelist = CHUNK_DIR / "filelist.txt"
    filelist.write_text("".join(f"file '{p}'\n" for p in all_mp3s))

    print(f"\nConcatenating {len(all_mp3s)} audio files...")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", str(filelist), "-c", "copy", str(OUTPUT_FILE)],
        capture_output=True, check=True,
    )

    size_kb = OUTPUT_FILE.stat().st_size / 1024
    print(f"\nOutput: {OUTPUT_FILE} ({size_kb:.0f} KB)")
    print("Done! Listen to test_narration.mp3 to evaluate the features.")


if __name__ == "__main__":
    main()
