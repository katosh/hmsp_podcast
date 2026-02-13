#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Audit vocabulary usage across all stories. Output a TSV report."""

import re
from pathlib import Path
from collections import Counter

VOCAB_FILE = Path("/Users/dotto/Projects/english/vocabulary.md")
STORY1_FILE = Path("/Users/dotto/Projects/english/story_clean.txt")
STORY2_FILE = Path("/Users/dotto/Projects/english/story2_clean.txt")
STORY3_FILE = Path("/Users/dotto/Projects/english/story3_clean.txt")
OUTPUT_FILE = Path("/Users/dotto/Projects/english/vocab_audit.md")


def extract_vocab_words(vocab_text: str) -> list[tuple[str, str]]:
    """Extract (word, section) pairs from vocabulary.md."""
    words = []
    current_section = "Starter Words"

    for line in vocab_text.splitlines():
        # Detect section headers
        m = re.match(r"^## (\d+\.\s+.+|Starter Words)", line)
        if m:
            current_section = m.group(1).strip()
            continue
        m = re.match(r"^### (.+)", line)
        if m:
            subsection = m.group(1).strip()
            # Skip non-word subsections
            if subsection in ("Superlative (Highest Quality)", "Excellent (High Quality)",
                              "Good (Above Average)", "Mediocre (Average/Middle Quality)",
                              "Poor (Below Average)", "Bad (Low Quality)", "Execrable (Worst Quality)"):
                current_section_sub = current_section + " > " + subsection
            else:
                current_section_sub = current_section + " > " + subsection
            continue

        # Match word entries: | **word** | definition |
        m = re.match(r"\|\s*\*\*(.+?)\*\*\s*\|", line)
        if m:
            word = m.group(1).strip()
            words.append((word, current_section))

    return words


def inflected_forms(word: str) -> list[str]:
    """Generate common English inflections of a base word."""
    forms = [word]
    # Skip multi-word or hyphenated terms — just match as-is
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
        # Handle consonant doubling for short words (e.g., gambol→gambolled)
        if (len(word) >= 3 and word[-1] not in 'aeiouwxy'
                and word[-2] in 'aeiou' and word[-3] not in 'aeiou'):
            doubled = word + word[-1]
            forms += [doubled + 'ed', doubled + 'ing']

    return forms


def count_word_in_text(word: str, text: str) -> int:
    """Count occurrences of a word in text (case-insensitive, word boundary).

    Matches the base form and common inflections (plurals, past tense, gerunds).
    """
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
    vocab_text = VOCAB_FILE.read_text()
    story1_text = STORY1_FILE.read_text()
    story2_text = STORY2_FILE.read_text()
    story3_text = STORY3_FILE.read_text()
    combined_text = story1_text + "\n" + story2_text + "\n" + story3_text

    vocab_words = extract_vocab_words(vocab_text)
    print(f"Extracted {len(vocab_words)} vocabulary words")

    # Count each word
    results = []
    for word, section in vocab_words:
        s1 = count_word_in_text(word, story1_text)
        s2 = count_word_in_text(word, story2_text)
        s3 = count_word_in_text(word, story3_text)
        total = s1 + s2 + s3
        results.append((word, section, s1, s2, s3, total))

    # Sort by total usage (ascending), then by section
    results.sort(key=lambda r: (r[5], r[1], r[0]))

    # Stats
    unused = [r for r in results if r[5] == 0]
    used_once = [r for r in results if r[5] == 1]
    used_twice = [r for r in results if r[5] == 2]
    used_more = [r for r in results if r[5] > 2]

    # Section-level stats
    section_stats: dict[str, dict] = {}
    for word, section, s1, s2, s3, total in results:
        if section not in section_stats:
            section_stats[section] = {"total": 0, "used": 0, "unused_words": []}
        section_stats[section]["total"] += 1
        if total > 0:
            section_stats[section]["used"] += 1
        else:
            section_stats[section]["unused_words"].append(word)

    # Write report
    lines = []
    lines.append("# Vocabulary Audit: Coverage Across All Three Stories\n")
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

    # Full table sorted by usage
    lines.append("\n## Full Word List (sorted by usage, ascending)\n")
    lines.append("| Word | Section | Story 1 | Story 2 | Story 3 | Total |")
    lines.append("|------|---------|---------|---------|---------|-------|")
    for word, section, s1, s2, s3, total in results:
        # Truncate section name for readability
        short_sec = section[:30] + "…" if len(section) > 30 else section
        lines.append(f"| {word} | {short_sec} | {s1} | {s2} | {s3} | {total} |")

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
