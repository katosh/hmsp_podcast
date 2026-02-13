#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Audit vocabulary usage across all stories. Output a markdown report.

Auto-discovers stories by globbing stories/*/clean.txt. Dynamic column
headers from directory names. No story dir argument needed.

Usage:
  uv run audit_vocab.py
"""

import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
VOCAB_FILE = SCRIPT_DIR / "vocabulary.md"
STORIES_DIR = SCRIPT_DIR / "stories"
OUTPUT_FILE = SCRIPT_DIR / "vocab_audit.md"


def extract_vocab_words(vocab_text: str) -> list[tuple[str, str]]:
    """Extract (word, section) pairs from vocabulary.md."""
    words = []
    current_section = "Starter Words"

    for line in vocab_text.splitlines():
        m = re.match(r"^## (\d+\.\s+.+|Starter Words)", line)
        if m:
            current_section = m.group(1).strip()
            continue
        m = re.match(r"^### (.+)", line)
        if m:
            continue

        m = re.match(r"\|\s*\*\*(.+?)\*\*\s*\|", line)
        if m:
            word = m.group(1).strip()
            words.append((word, current_section))

    return words


def inflected_forms(word: str) -> list[str]:
    forms = [word]
    if ' ' in word or '-' in word:
        return forms

    if word.endswith('e'):
        forms += [word + 's', word + 'd', word[:-1] + 'ing', word + 'ly']
    elif word.endswith('y') and len(word) > 2 and word[-2] not in 'aeiou':
        forms += [word + 's', word[:-1] + 'ies', word[:-1] + 'ied',
                  word + 'ing', word[:-1] + 'ily']
    elif word.endswith(('s', 'sh', 'ch', 'x', 'z')):
        forms += [word + 'es', word + 'ed', word + 'ing', word + 'ly']
    else:
        forms += [word + 's', word + 'es', word + 'ed', word + 'ing',
                  word + 'ly']
        if (len(word) >= 3 and word[-1] not in 'aeiouwxy'
                and word[-2] in 'aeiou' and word[-3] not in 'aeiou'):
            doubled = word + word[-1]
            forms += [doubled + 'ed', doubled + 'ing']

    return forms


def count_word_in_text(word: str, text: str) -> int:
    total = 0
    for form in inflected_forms(word):
        escaped = re.escape(form)
        pattern = r'\b' + escaped + r'\b'
        try:
            total += len(re.findall(pattern, text, re.IGNORECASE))
        except re.error:
            pass
    return total


def main():
    # Auto-discover stories
    story_files = sorted(STORIES_DIR.glob("*/clean.txt"))
    if not story_files:
        print(f"No stories found in {STORIES_DIR}/*/clean.txt")
        return

    story_names: list[str] = []
    story_texts: list[str] = []
    for f in story_files:
        name = f.parent.name
        story_names.append(name)
        story_texts.append(f.read_text())

    print(f"Found {len(story_names)} stories: {', '.join(story_names)}")

    vocab_text = VOCAB_FILE.read_text()
    vocab_words = extract_vocab_words(vocab_text)
    print(f"Extracted {len(vocab_words)} vocabulary words")

    # Count each word across all stories
    results = []
    for word, section in vocab_words:
        counts = [count_word_in_text(word, text) for text in story_texts]
        total = sum(counts)
        results.append((word, section, counts, total))

    results.sort(key=lambda r: (r[3], r[1], r[0]))

    # Stats
    unused = [r for r in results if r[3] == 0]
    used_once = [r for r in results if r[3] == 1]
    used_twice = [r for r in results if r[3] == 2]
    used_more = [r for r in results if r[3] > 2]

    section_stats: dict[str, dict] = {}
    for word, section, counts, total in results:
        if section not in section_stats:
            section_stats[section] = {"total": 0, "used": 0, "unused_words": []}
        section_stats[section]["total"] += 1
        if total > 0:
            section_stats[section]["used"] += 1
        else:
            section_stats[section]["unused_words"].append(word)

    # Write report
    n_stories = len(story_names)
    lines = []
    lines.append(f"# Vocabulary Audit: Coverage Across {n_stories} Stories\n")
    lines.append(f"**Total vocabulary words:** {len(results)}")
    lines.append(f"**Used in at least one story:** {len(results) - len(unused)} ({(len(results) - len(unused)) / len(results) * 100:.0f}%)")
    lines.append(f"**Never used:** {len(unused)} ({len(unused) / len(results) * 100:.0f}%)")
    lines.append(f"**Used once:** {len(used_once)}")
    lines.append(f"**Used twice:** {len(used_twice)}")
    lines.append(f"**Used 3+ times:** {len(used_more)}")
    lines.append("")

    # Section summary table
    lines.append("## Section Coverage\n")
    lines.append("| Section | Used | Total | % | Unused |")
    lines.append("|---------|------|-------|---|--------|")
    for section in section_stats:
        s = section_stats[section]
        pct = s["used"] / s["total"] * 100 if s["total"] > 0 else 0
        unused_count = s["total"] - s["used"]
        lines.append(f"| {section} | {s['used']} | {s['total']} | {pct:.0f}% | {unused_count} |")

    # Never-used words grouped by section
    lines.append("\n## Never-Used Words (by Section)\n")
    for section in section_stats:
        s = section_stats[section]
        if s["unused_words"]:
            lines.append(f"### {section} ({len(s['unused_words'])} unused)")
            lines.append(", ".join(s["unused_words"]))
            lines.append("")

    # Full table with dynamic story columns
    lines.append("\n## Full Word List (sorted by usage, ascending)\n")
    header = "| Word | Section | " + " | ".join(story_names) + " | Total |"
    sep = "|------|---------|" + "|".join("---------" for _ in story_names) + "|-------|"
    lines.append(header)
    lines.append(sep)
    for word, section, counts, total in results:
        short_sec = section[:30] + "\u2026" if len(section) > 30 else section
        counts_str = " | ".join(str(c) for c in counts)
        lines.append(f"| {word} | {short_sec} | {counts_str} | {total} |")

    report = "\n".join(lines)
    OUTPUT_FILE.write_text(report)
    print(f"\nReport written to {OUTPUT_FILE}")

    # Print summary to stdout
    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Total words:    {len(results)}")
    print(f"Used (1+ time): {len(results) - len(unused)} ({(len(results) - len(unused)) / len(results) * 100:.0f}%)")
    print(f"Never used:     {len(unused)} ({len(unused) / len(results) * 100:.0f}%)")
    print(f"Used once:      {len(used_once)}")
    print(f"Used 2x:        {len(used_twice)}")
    print(f"Used 3+:        {len(used_more)}")

    print(f"\nSections with most unused words:")
    ranked = sorted(section_stats.items(), key=lambda x: len(x[1]["unused_words"]), reverse=True)
    for section, s in ranked[:10]:
        print(f"  {section}: {len(s['unused_words'])} unused / {s['total']} total")


if __name__ == "__main__":
    main()
