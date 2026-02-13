#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["mutagen", "Pillow"]
# ///
"""Prepare an enhanced podcast MP3 with chapters, artwork, and metadata.

Takes the concatenated narration MP3, embeds:
  - ID3v2.4 global metadata (title, artist, album, cover, transcript)
  - CHAP frames with per-chapter artwork (one illustration per story part)
  - CTOC frame for chapter-skip navigation
  - Generates Podcasting 2.0 chapters.json (all scenes)
  - Generates RSS feed template

Usage:
  uv run prepare_podcast.py stories/salon
"""

import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree, indent

from mutagen.id3 import (
    ID3, APIC, CHAP, COMM, CTOC, TALB, TCON, TDRC, TIT2, TLAN, TPE1,
    USLT,
)

# CTOC flags: TOP_LEVEL = 0x02, ORDERED = 0x01
CTOC_TOP_LEVEL = 0x02
CTOC_ORDERED = 0x01
from mutagen.mp3 import MP3
from PIL import Image

ARTWORK_SIZE = 300   # Square dimension for chapter art embedded in ID3 CHAP frames
COVER_SIZE = 3000    # Square dimension for standalone cover/art files
EMBED_COVER_SIZE = 600  # Square dimension for cover art embedded in ID3 APIC
ARTWORK_QUALITY = 85  # JPEG quality


# ── Helpers ─────────────────────────────────────────────────────────────────

def get_chapters_from_m4b(m4b_path: Path) -> list[dict]:
    """Read chapter markers from M4B via ffprobe."""
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_chapters", str(m4b_path)],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(result.stdout)
    chapters = []
    for ch in data["chapters"]:
        chapters.append({
            "title": ch["tags"]["title"],
            "start": float(ch["start_time"]),
            "end": float(ch["end_time"]),
        })
    return chapters


def center_crop_square(img: Image.Image) -> Image.Image:
    """Center-crop an image to a square."""
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    return img.crop((left, top, left + side, top + side))


def prepare_artwork(png_path: Path, output_jpg: Path,
                    size: int = ARTWORK_SIZE) -> bytes:
    """Center-crop and resize an illustration to square JPEG."""
    img = Image.open(png_path)
    img = center_crop_square(img)
    img = img.resize((size, size), Image.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    img.save(output_jpg, "JPEG", quality=ARTWORK_QUALITY)
    # Also return as bytes for embedding
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=ARTWORK_QUALITY)
    return buf.getvalue()


# ── ID3 embedding ───────────────────────────────────────────────────────────

def embed_metadata(mp3_path: Path, chapters: list[dict],
                   manifest: list[dict], cover_bytes: bytes,
                   transcript: str, chapter_art: dict[str, int],
                   art_dir: Path, title: str, artist: str,
                   album: str, genre: str, year: str, language: str,
                   description: str):
    """Embed full ID3v2.4 metadata into the MP3."""
    audio = MP3(str(mp3_path))

    # Start fresh with ID3v2.4
    audio.delete()
    audio.save()
    tag = ID3(str(mp3_path))

    # Global tags
    tag.add(TIT2(encoding=3, text=[title]))
    tag.add(TPE1(encoding=3, text=[artist]))
    tag.add(TALB(encoding=3, text=[album]))
    tag.add(TCON(encoding=3, text=[genre]))
    tag.add(TDRC(encoding=3, text=[year]))
    tag.add(TLAN(encoding=3, text=[language]))
    tag.add(COMM(encoding=3, lang="eng", desc="", text=[description]))

    # Cover art
    tag.add(APIC(
        encoding=3, mime="image/jpeg", type=3,
        desc="Cover", data=cover_bytes,
    ))

    # Full transcript as unsynchronized lyrics
    tag.add(USLT(encoding=3, lang="eng", desc="Transcript", text=transcript))

    # Chapter frames
    chapter_ids = []
    for i, ch in enumerate(chapters):
        chap_id = f"chap{i}"
        chapter_ids.append(chap_id)

        # Find artwork for this chapter (match longest key first
        # so "Part II" matches before "Part I")
        short_title = ch["title"]
        art_idx = None
        for key in sorted(chapter_art, key=len, reverse=True):
            if re.search(rf"\b{re.escape(key)}\b", short_title):
                art_idx = chapter_art[key]
                break
        if art_idx is None:
            art_idx = chapter_art.get("Title", 0)

        # Get artwork filename from manifest
        art_entry = manifest[art_idx]
        art_file = art_entry["file"] if isinstance(art_entry, dict) else art_entry
        art_jpg = art_dir / art_file.replace(".png", ".jpg")

        sub_frames = [TIT2(encoding=3, text=[ch["title"]])]
        if art_jpg.exists():
            art_bytes = art_jpg.read_bytes()
            sub_frames.append(APIC(
                encoding=3, mime="image/jpeg", type=3,
                desc=f"Chapter {i}", data=art_bytes,
            ))

        start_ms = int(ch["start"] * 1000)
        end_ms = int(ch["end"] * 1000)

        tag.add(CHAP(
            element_id=chap_id,
            start_time=start_ms,
            end_time=end_ms,
            sub_frames=sub_frames,
        ))

    # Table of contents
    tag.add(CTOC(
        element_id="toc",
        flags=CTOC_TOP_LEVEL | CTOC_ORDERED,
        child_element_ids=chapter_ids,
        sub_frames=[TIT2(encoding=3, text=["Table of Contents"])],
    ))

    tag.save(v2_version=4)


# ── Podcasting 2.0 chapters ────────────────────────────────────────────────

def generate_chapters_json(chapters: list[dict], manifest: list[dict],
                           output_path: Path, title: str, artist: str,
                           base_url: str = "https://example.com/podcast"):
    """Generate Podcasting 2.0 chapters.json with all scenes."""
    scenes = []
    for entry in manifest:
        filename = entry["file"] if isinstance(entry, dict) else entry
        name = entry.get("name", filename.replace(".png", ""))
        timestamp = entry.get("timestamp", "00:00")
        chapter = entry.get("chapter", "")

        # Parse MM:SS to seconds
        parts = timestamp.split(":")
        start_sec = int(parts[0]) * 60 + int(parts[1]) if len(parts) == 2 else 0

        scene_title = f"{chapter} — {name.replace('_', ' ').title()}" if chapter else name
        img_name = filename.replace(".png", ".jpg")

        scenes.append({
            "startTime": start_sec,
            "title": scene_title,
            "img": f"{base_url}/art/{img_name}",
        })

    doc = {
        "version": "1.2.0",
        "title": title,
        "author": artist,
        "chapters": scenes,
    }

    output_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False))


# ── RSS feed ────────────────────────────────────────────────────────────────

def generate_rss_feed(output_path: Path, duration_secs: int, file_size: int,
                      title: str, artist: str, album: str, description: str,
                      story_name: str,
                      base_url: str = "https://example.com/podcast"):
    """Generate RSS feed template with iTunes + Podcasting 2.0 namespaces."""
    rss = Element("rss", version="2.0")
    rss.set("xmlns:itunes", "http://www.itunes.com/dtds/podcast-1.0.dtd")
    rss.set("xmlns:podcast", "https://podcastindex.org/namespace/1.0")

    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = album
    SubElement(channel, "description").text = (
        "Audiobooks that teach rare English vocabulary through "
        "vivid historical fiction. No definitions, no flashcards — "
        "just stories that make listening a natural act of learning."
    )
    SubElement(channel, "language").text = "en"
    SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}author").text = artist
    cat = SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}category")
    cat.set("text", "Education")
    SubElement(cat, "{http://www.itunes.com/dtds/podcast-1.0.dtd}category").set(
        "text", "Language Learning")
    SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}image").set(
        "href", f"{base_url}/art/cover.jpg")
    SubElement(channel, "{https://podcastindex.org/namespace/1.0}locked").text = "no"

    # Episode
    item = SubElement(channel, "item")
    SubElement(item, "title").text = title
    SubElement(item, "description").text = description
    enc = SubElement(item, "enclosure")
    enc.set("url", f"{base_url}/{story_name}_podcast.mp3")
    enc.set("length", str(file_size))
    enc.set("type", "audio/mpeg")
    SubElement(item, "{http://www.itunes.com/dtds/podcast-1.0.dtd}duration").text = str(
        duration_secs)
    SubElement(item, "{http://www.itunes.com/dtds/podcast-1.0.dtd}episode").text = "1"
    SubElement(
        item, "{http://www.itunes.com/dtds/podcast-1.0.dtd}episodeType"
    ).text = "full"

    # Podcasting 2.0 extensions
    chap_el = SubElement(item, "{https://podcastindex.org/namespace/1.0}chapters")
    chap_el.set("url", f"{base_url}/chapters.json")
    chap_el.set("type", "application/json+chapters")

    trans_el = SubElement(item, "{https://podcastindex.org/namespace/1.0}transcript")
    trans_el.set("url", f"{base_url}/transcript.srt")
    trans_el.set("type", "application/srt")

    tree = ElementTree(rss)
    indent(tree, space="  ")
    tree.write(str(output_path), encoding="unicode", xml_declaration=True)


# ── SRT → WebVTT ──────────────────────────────────────────────────────────

def convert_srt_to_vtt(srt_path: Path, vtt_path: Path):
    """Convert SRT subtitles to WebVTT format."""
    text = srt_path.read_text()
    lines = []
    lines.append("WEBVTT")
    lines.append("")
    for block in re.split(r"\n\n+", text.strip()):
        parts = block.strip().split("\n")
        if len(parts) < 3:
            continue
        # Sequence number
        lines.append(parts[0])
        # Timestamp: replace commas with dots
        lines.append(parts[1].replace(",", "."))
        # Content lines
        lines.extend(parts[2:])
        lines.append("")
    vtt_path.write_text("\n".join(lines))


# ── Chapter entry guide ───────────────────────────────────────────────────

def generate_chapter_guide(chapters: list[dict], chapter_art: dict[str, int],
                           manifest: list[dict], album: str,
                           output_path: Path):
    """Generate copy-paste chapter data for podcast hosting dashboards."""
    lines = []
    lines.append(f"HMSP — {album}")
    lines.append("=" * 60)
    lines.append("")
    lines.append("Copy-paste each field into the chapter editor.")
    lines.append("Upload artwork from: podcast/art/")

    for i, ch in enumerate(chapters):
        start = ch["start"]
        m, s = divmod(int(start), 60)

        # Find matching art
        art_idx = None
        for key in sorted(chapter_art, key=len, reverse=True):
            if re.search(rf"\b{re.escape(key)}\b", ch["title"]):
                art_idx = chapter_art[key]
                break
        if art_idx is None:
            art_idx = chapter_art.get("Title", 0)

        art_entry = manifest[art_idx]
        art_file = art_entry["file"] if isinstance(art_entry, dict) else art_entry
        art_jpg = art_file.replace(".png", ".jpg")

        # Build a short summary from chapter title
        summary = ch["title"]

        lines.append("")
        lines.append("-" * 60)
        lines.append(f"CHAPTER {i + 1}")
        lines.append("-" * 60)
        lines.append(f"Time:       {m:02d}:{s:02d}")
        lines.append(f"Title:      {ch['title']}")
        lines.append(f"Image:      {art_jpg}")
        lines.append(f"Summary:    {summary}")

    output_path.write_text("\n".join(lines) + "\n")


# ── Descriptions ──────────────────────────────────────────────────────────

def generate_descriptions(title: str, artist: str, album: str,
                          description: str, video_id: str,
                          output_path: Path):
    """Generate show and episode descriptions for podcast hosting."""
    lines = []
    lines.append(f"HMSP — {album}")
    lines.append(f"A podcast by {artist}")
    lines.append("")
    lines.append("=" * 80)
    lines.append("SHOW DESCRIPTION")
    lines.append("=" * 80)
    lines.append("")
    lines.append(
        "Each episode immerses you in a different world — historical, "
        "scientific, philosophical — where rare English words appear not as "
        "vocabulary lessons but as the natural language of the story. You "
        "absorb words like caliginous, tergiversate, and susurrant the way "
        "you would in life: from context, without interruption."
    )
    lines.append("")
    lines.append(
        "Every episode is produced with AI tools: the writing, narration, "
        "illustrations, and music are AI-generated under close human "
        "direction. We commission extensive research to ensure factual "
        "accuracy, but the nature of AI-assisted production means we cannot "
        "guarantee that every historical or scientific detail is correct. "
        "When in doubt, verify independently."
    )
    lines.append("")
    lines.append(f"Created by {artist}.")
    lines.append("")
    lines.append("=" * 80)
    lines.append(f"EPISODE — {title}")
    lines.append("=" * 80)
    lines.append("")
    lines.append(description)
    lines.append("")
    lines.append(
        "Full transcript and chapter illustrations included."
    )
    if video_id:
        lines.append("")
        lines.append(
            f"Watch with illustrated visuals and time-synced subtitles "
            f"on YouTube: https://youtu.be/{video_id}"
        )
    lines.append("")
    lines.append(
        f"Produced with ElevenLabs (narration), Gemini (illustrations), "
        f"and Claude (writing and orchestration)."
    )

    output_path.write_text("\n".join(lines) + "\n")


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("Usage: uv run prepare_podcast.py stories/{story}")
        sys.exit(1)

    story_dir = Path(args[0])
    config = json.loads((story_dir / "config.json").read_text())
    podcast_cfg = config.get("podcast")
    if not podcast_cfg:
        print(f"Error: no podcast config in {story_dir}/config.json")
        sys.exit(1)

    story_name = story_dir.name
    title = config.get("title", story_name)
    artist = config.get("artist", "")
    album = config.get("album", "Rare Vocabulary in Context")
    year = config.get("year", "2026")
    genre = podcast_cfg.get("genre", "Podcast")
    language = podcast_cfg.get("language", "eng")
    description = podcast_cfg.get("description", "")
    chapter_art = {k: int(v) for k, v in podcast_cfg["chapter_art"].items()}

    source_mp3 = story_dir / "narration" / "narration.mp3"
    m4b_file = story_dir / "narration" / "narration.m4b"
    visuals_dir = story_dir / "visuals"
    manifest_path = visuals_dir / "manifest.json"
    # Prefer dedicated square podcast cover over 16:9 thumbnail
    podcast_cover = visuals_dir / "podcast_cover.png"
    thumbnail = podcast_cover if podcast_cover.exists() else visuals_dir / "thumbnail.png"
    transcript_file = story_dir / "clean.txt"

    srt_file = story_dir / "narration" / "subtitles.srt"
    result_file = story_dir / "upload" / "result.json"

    output_dir = story_dir / "podcast"
    output_mp3 = output_dir / "podcast.mp3"
    art_dir = output_dir / "art"
    chapters_json = output_dir / "chapters.json"
    feed_xml = output_dir / "feed.xml"
    vtt_file = output_dir / "subtitles.vtt"
    guide_file = output_dir / "chapter_entry_guide.txt"
    desc_file = output_dir / "descriptions.txt"

    if not source_mp3.exists():
        print(f"Error: source MP3 not found: {source_mp3}")
        sys.exit(1)

    output_dir.mkdir(exist_ok=True)
    art_dir.mkdir(exist_ok=True)

    # Load data
    chapters = get_chapters_from_m4b(m4b_file)
    manifest = json.loads(manifest_path.read_text())
    transcript = transcript_file.read_text()

    print(f"Source:   {source_mp3}")
    print(f"Chapters: {len(chapters)}")
    print(f"Scenes:   {len(manifest)}")
    print(f"Output:   {output_dir}/")
    print()

    # 1. Prepare chapter artwork
    print("Preparing chapter artwork...")
    for entry in manifest:
        filename = entry["file"] if isinstance(entry, dict) else entry
        png_path = visuals_dir / filename
        jpg_path = art_dir / filename.replace(".png", ".jpg")

        if jpg_path.exists() and jpg_path.stat().st_size > 1000:
            continue

        if not png_path.exists():
            print(f"  Warning: {filename} not found, skipping")
            continue

        prepare_artwork(png_path, jpg_path)
        size_kb = jpg_path.stat().st_size / 1024
        print(f"  \u2713 {jpg_path.name} ({size_kb:.0f} KB)")

    # Cover art — full-res file + smaller embed for ID3
    cover_jpg = art_dir / "cover.jpg"
    print("Preparing cover art...")
    prepare_artwork(thumbnail, cover_jpg, size=COVER_SIZE)
    cover_bytes = prepare_artwork(thumbnail, art_dir / "_embed_cover.jpg",
                                  size=EMBED_COVER_SIZE)
    (art_dir / "_embed_cover.jpg").unlink(missing_ok=True)
    print(f"  \u2713 cover.jpg (file: {cover_jpg.stat().st_size/1024:.0f} KB, "
          f"embed: {len(cover_bytes)/1024:.0f} KB)")
    print()

    # 2. Copy MP3 and embed metadata
    print("Copying MP3 and embedding metadata...")
    shutil.copy2(source_mp3, output_mp3)
    embed_metadata(output_mp3, chapters, manifest, cover_bytes, transcript,
                   chapter_art, art_dir, title, artist, album, genre, year,
                   language, description)

    mp3_size = output_mp3.stat().st_size
    mp3_mb = mp3_size / (1024 * 1024)
    print(f"  \u2713 {output_mp3.name} ({mp3_mb:.1f} MB)")
    print(f"    {len(chapters)} CHAP frames + CTOC + cover + transcript")
    print()

    # 3. Generate Podcasting 2.0 chapters.json
    print("Generating chapters.json...")
    generate_chapters_json(chapters, manifest, chapters_json, title, artist)
    print(f"  \u2713 {chapters_json.name} ({len(manifest)} scenes)")

    # 4. Generate RSS feed template
    print("Generating RSS feed template...")
    duration = int(chapters[-1]["end"]) if chapters else 0
    generate_rss_feed(feed_xml, duration, mp3_size, title, artist, album,
                      description, story_name)
    print(f"  \u2713 {feed_xml.name}")

    # 5. Convert SRT to WebVTT
    if srt_file.exists():
        print("Converting subtitles to WebVTT...")
        convert_srt_to_vtt(srt_file, vtt_file)
        print(f"  \u2713 {vtt_file.name}")
    else:
        print(f"  Skipping WebVTT (no SRT at {srt_file})")

    # 6. Generate chapter entry guide
    print("Generating chapter entry guide...")
    generate_chapter_guide(chapters, chapter_art, manifest, album, guide_file)
    print(f"  \u2713 {guide_file.name}")

    # 7. Generate descriptions
    video_id = ""
    if result_file.exists():
        video_id = json.loads(result_file.read_text()).get("id", "")
    print("Generating descriptions...")
    generate_descriptions(title, artist, album, description, video_id,
                          desc_file)
    print(f"  \u2713 {desc_file.name}")
    print()

    # Summary
    art_count = len(list(art_dir.glob("*.jpg")))
    print(f"Done! Podcast files in {output_dir}/")
    print(f"  MP3:       {output_mp3.name} ({mp3_mb:.1f} MB, {len(chapters)} chapters)")
    print(f"  Art:       {art_count} images in art/ (3000\u00d73000 JPEG)")
    print(f"  Chapters:  {chapters_json.name}")
    print(f"  Feed:      {feed_xml.name} (update URLs before publishing)")
    print(f"  Subtitles: {vtt_file.name}")
    print(f"  Guide:     {guide_file.name}")
    print(f"  Desc:      {desc_file.name}")


if __name__ == "__main__":
    main()
