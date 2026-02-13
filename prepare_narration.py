#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Convert a clean story text into a TTS-annotated narration file.

Adds:
  - %% VOICE directives with per-section voice settings
  - <break> tags for section transitions and dramatic pauses
  - Spelled-out Roman numerals in part headers
  - %% NOTE comments for human reference
"""

import re
from pathlib import Path

CLEAN = Path("/Users/dotto/Projects/english/story3_clean.txt")
NARRATED = Path("/Users/dotto/Projects/english/story3_narrated.txt")

ROMAN_TO_WORD = {
    "I": "One", "II": "Two", "III": "Three", "IV": "Four", "V": "Five",
    "VI": "Six", "VII": "Seven", "VIII": "Eight", "IX": "Nine", "X": "Ten",
}

# ── Voice profiles ──────────────────────────────────────────────────────────
# Tuned for eleven_multilingual_v2 with voice lfBVYbXnblkOddWFfEIg
#
# stability:        0.0–1.0  Lower = more emotional range, higher = steadier
# similarity_boost: 0.0–1.0  How closely to match the original voice sample
# style:            0.0–1.0  Amplifies the voice's natural style traits
# speed:            0.7–1.2  Playback speed
#
# Guidelines (wider ranges for audible contrast):
#   Title / headers        → stability 0.65, style 0.10, speed 0.82  (steady, authoritative)
#   Descriptive narration  → stability 0.45–0.50, style 0.28–0.35   (warm, moderate)
#   Emotional passages     → stability 0.25–0.28, style 0.50–0.55   (expressive, intimate)
#   Dramatic action        → stability 0.20–0.35, style 0.45–0.60   (urgent, visceral)
#   Reflective / slow      → stability 0.60, style 0.15, speed 0.85 (measured, calm)

VOICE_PROFILES = {
    "title":  "stability=0.65, similarity_boost=0.75, style=0.10, speed=0.82",
    "part1":  "stability=0.45, similarity_boost=0.75, style=0.35, speed=0.92",
    "part2":  "stability=0.50, similarity_boost=0.75, style=0.30, speed=0.93",
    "part3":  "stability=0.28, similarity_boost=0.80, style=0.50, speed=0.90",
    "part4":  "stability=0.40, similarity_boost=0.75, style=0.40, speed=0.94",
    "part5":  "stability=0.50, similarity_boost=0.75, style=0.28, speed=0.92",
    "part6":  "stability=0.25, similarity_boost=0.80, style=0.55, speed=0.88",
    "part7":  "stability=0.45, similarity_boost=0.75, style=0.35, speed=0.88",
    "part8":  "stability=0.35, similarity_boost=0.80, style=0.45, speed=0.96",
    "part9":  "stability=0.20, similarity_boost=0.80, style=0.60, speed=0.98",
    "part10": "stability=0.60, similarity_boost=0.75, style=0.15, speed=0.85",
}

SECTION_NOTES = {
    "part1":  "Arrival in Paris — sensory, descriptive, warm",
    "part2":  "The Encyclopédie — intellectual energy, admiration",
    "part3":  "Rousseau's rupture — emotional, mournful",
    "part4":  "D'Holbach's dinners — lively, convivial, daring",
    "part5":  "Art criticism and opera — analytical, sharp",
    "part6":  "Julie de Lespinasse — intimate, tragic, tender",
    "part7":  "Franklin and Voltaire — grandeur, historical weight, elegiac",
    "part8":  "Financial crisis — darkening, urgent, ominous",
    "part9":  "Revolution — dramatic, fast-paced, visceral",
    "part10": "Epilogue — reflective, measured, final",
}

# ── Dramatic pauses ─────────────────────────────────────────────────────────
# (search_text, insert_before, insert_after)
# Pauses around key dialogue, revelations, and transitions.

DRAMATIC_PAUSES = [
    # Part I — Marmontel's whispered advice
    ('"You will find," Marmontel whispered',
     '\n<break time="0.8s" />\n',
     None),
    ("the most useful piece of advice she received in her first decade in Paris.",
     None,
     '\n\n<break time="1.0s" />'),

    # Part III — Julie's quote about rifts
    ('"The cruelest rifts,"',
     '\n<break time="1.0s" />\n',
     None),
    ('friends quarrel over principles."',
     None,
     '\n\n<break time="1.0s" />'),

    # Part IV — Hume atheist exchange
    ('"I have never met one,"',
     '\n<break time="0.8s" />\n',
     None),
    ('"The three others have not made up their minds."',
     None,
     '\n\n<break time="1.0s" />'),

    # Part VI — Julie's death revelation
    ("Julie herself died in May 1776",
     '\n<break time="1.0s" />\n',
     None),

    # Part VI — keeping counsel
    ("Some truths, she had learned",
     '\n<break time="0.8s" />\n',
     None),

    # Part VII — Voltaire's benediction
    ('"God and Liberty."',
     None,
     '\n<break time="1.5s" />'),

    # Part VII — deaths
    ("Voltaire died five weeks later",
     '\n<break time="1.0s" />\n',
     None),

    # Part VIII — bread prices
    ("The insufficiency of grain was not a metaphor but a death sentence.",
     None,
     '\n\n<break time="1.0s" />'),

    # Part IX — Bastille
    ("On July 14, the Bastille fell",
     '\n<break time="1.0s" />\n',
     None),

    # Part IX — reading the Declaration
    ("Marguerite read the document with trembling hands",
     '\n<break time="1.0s" />\n',
     None),

    # Part IX — Terror
    ("the Terror, with its infernal tribunals",
     '<break time="0.8s" /> ',
     None),

    # Part X — Condorcet's death
    ('had died in a prison cell that March',
     None,
     ' <break time="1.0s" />'),

    # Part X — final lines
    ('"I disagree — tell me more."',
     None,
     '\n\n<break time="2.0s" />'),
]


def main():
    text = CLEAN.read_text()
    lines = text.splitlines()
    out: list[str] = []
    current_part = 0

    # ── File header ──
    out.append("%% NOTE: TTS-annotated narration file for Story 3")
    out.append("%% NOTE: Format: %% VOICE sets voice params; <break> inserts pauses")
    out.append("%% NOTE: Model: eleven_multilingual_v2 | Voice: lfBVYbXnblkOddWFfEIg")
    out.append("")

    title_done = False
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # ── Title ──
        if stripped == "The Salon on the Rue Saint-Honore" and not title_done:
            out.append(f'%% VOICE: {VOICE_PROFILES["title"]}')
            out.append("%% NOTE: Title — slow, authoritative, measured")
            out.append("")
            out.append(stripped)
            out.append("")
            out.append('<break time="3.0s" />')
            out.append("")
            title_done = True
            i += 1
            continue

        # ── Part headers ──
        part_match = re.match(
            r"^Part (X|IX|VIII|VII|VI|V|IV|III|II|I): (.+)$", stripped
        )
        if part_match:
            roman, subtitle = part_match.group(1), part_match.group(2)
            word = ROMAN_TO_WORD[roman]
            current_part += 1
            key = f"part{current_part}"

            # Inter-section break
            if current_part > 1:
                out.append("")
                out.append('<break time="3.0s" />')

            out.append("")
            out.append(f'%% VOICE: {VOICE_PROFILES.get(key, VOICE_PROFILES["part1"])}')
            out.append(f"%% NOTE: {SECTION_NOTES.get(key, subtitle)}")
            out.append("")
            out.append(f"Part {word}. {subtitle}.")
            out.append("")
            out.append('<break time="2.0s" />')
            out.append("")
            i += 1
            continue

        # ── "The End" ──
        if stripped == "The End":
            out.append("")
            out.append('<break time="2.0s" />')
            out.append("")
            out.append("The End.")
            i += 1
            continue

        # ── Blank lines between parts (skip extras) ──
        if stripped == "" and i > 0 and i < len(lines) - 1:
            # Check if next non-blank line is a Part header
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                j += 1
            if j < len(lines) and re.match(r"^Part [IVX]+:", lines[j].strip()):
                i = j  # skip to the header, we'll add our own spacing
                continue

        # ── Regular text ──
        out.append(line)
        i += 1

    result = "\n".join(out)

    # ── Apply dramatic pauses ──
    for search, before, after in DRAMATIC_PAUSES:
        if search in result:
            if before:
                result = result.replace(search, before + search, 1)
            if after:
                result = result.replace(search, search + after, 1)
        else:
            print(f"  Warning: dramatic pause target not found: {search[:50]}...")

    NARRATED.write_text(result)
    print(f"Written {len(result):,} chars to {NARRATED}")
    print(f"Sections: {current_part}")


if __name__ == "__main__":
    main()
