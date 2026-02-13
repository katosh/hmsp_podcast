#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["httpx"]
# ///
"""Download reference images from Wikimedia Commons for visual reference.

Reads URL map from {story_dir}/references.json, outputs to {story_dir}/references/.

Usage:
  uv run download_references.py stories/salon
"""

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

USER_AGENT = "VocabStoryRefs/1.0 (github.com/katosh; educational project)"


def wikimedia_image_url(file_page_url: str) -> str | None:
    match = re.search(r'/wiki/File:(.+)$', file_page_url)
    if not match:
        return None
    filename = unquote(match.group(1)).replace(" ", "_")
    md5 = hashlib.md5(filename.encode()).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/{md5[0]}/{md5[:2]}/{filename}"


def download_with_curl(url: str, dest: Path) -> bool:
    result = subprocess.run(
        ["curl", "-sL", "-o", str(dest), "-w", "%{http_code}",
         "-A", USER_AGENT, url],
        capture_output=True, text=True, timeout=60,
    )
    code = result.stdout.strip()
    if code == "200" and dest.exists() and dest.stat().st_size > 1000:
        return True
    dest.unlink(missing_ok=True)
    return False


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run download_references.py stories/{story}")
        sys.exit(1)

    story_dir = Path(sys.argv[1])
    refs_json = story_dir / "references.json"
    if not refs_json.exists():
        print(f"Error: {refs_json} not found")
        sys.exit(1)

    images: dict[str, str] = json.loads(refs_json.read_text())
    refs_dir = story_dir / "references"
    refs_dir.mkdir(exist_ok=True)

    total = len(images)
    downloaded = 0
    skipped = 0
    failed = 0

    for label, wiki_url in images.items():
        ext_match = re.search(r'\.(jpg|jpeg|png|gif|svg)$', wiki_url, re.IGNORECASE)
        ext = ext_match.group(1).lower() if ext_match else "jpg"
        dest = refs_dir / f"{label}.{ext}"

        if dest.exists() and dest.stat().st_size > 1000:
            print(f"  SKIP  {label} (already exists)")
            skipped += 1
            continue

        print(f"  [{downloaded + failed + 1}/{total}] {label}...", end=" ", flush=True)

        try:
            img_url = wikimedia_image_url(wiki_url)
            if not img_url:
                print("FAIL (no image URL resolved)")
                failed += 1
                continue

            if download_with_curl(img_url, dest):
                size_kb = dest.stat().st_size / 1024
                print(f"OK ({size_kb:.0f} KB)")
                downloaded += 1
            else:
                print(f"FAIL (curl download failed)")
                failed += 1
        except Exception as e:
            print(f"FAIL ({e})")
            failed += 1

        time.sleep(0.5)

    print(f"\nDone: {downloaded} downloaded, {skipped} skipped, {failed} failed")
    print(f"Images in: {refs_dir}")


if __name__ == "__main__":
    main()
