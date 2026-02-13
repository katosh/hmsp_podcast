#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["elevenlabs", "httpx"]
# ///
"""Run ElevenLabs Scribe STT on an audio file.

Usage:
  uv run transcribe_audio.py stories/palimpsest
"""

import json
import os
import sys
from pathlib import Path

from elevenlabs import ElevenLabs

API_KEY = os.environ.get("ELEVEN_LABS_API_KEY", "")


def main():
    if not API_KEY:
        print("Error: ELEVEN_LABS_API_KEY not set")
        sys.exit(1)

    if len(sys.argv) < 2:
        print("Usage: uv run transcribe_audio.py stories/{story}")
        sys.exit(1)

    story_dir = Path(sys.argv[1])
    audio_path = story_dir / "narration" / "narration.mp3"
    cache_path = story_dir / "narration" / "stt.json"

    if cache_path.exists():
        data = json.loads(cache_path.read_text())
        print(f"Cached STT exists: {len(data)} words")
        sys.exit(0)

    if not audio_path.exists():
        print(f"Error: audio not found: {audio_path}")
        sys.exit(1)

    size_mb = audio_path.stat().st_size / (1024 * 1024)
    print(f"Transcribing {audio_path.name} ({size_mb:.0f} MB) via ElevenLabs Scribe...")
    print("(this may take a few minutes)", flush=True)

    client = ElevenLabs(api_key=API_KEY)
    with open(audio_path, "rb") as f:
        result = client.speech_to_text.convert(
            file=f, model_id="scribe_v1", language_code="eng",
            timestamps_granularity="word",
        )

    words = []
    if hasattr(result, "words") and result.words:
        for w in result.words:
            words.append({
                "text": w.text.strip() if hasattr(w, "text") else str(w),
                "start": float(w.start) if hasattr(w, "start") else 0.0,
                "end": float(w.end) if hasattr(w, "end") else 0.0,
            })

    print(f"Transcribed: {len(words)} words")
    cache_path.write_text(json.dumps(words))
    print(f"Cached to {cache_path.name}")


if __name__ == "__main__":
    main()
