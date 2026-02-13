#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "Pillow"]
# ///
"""Generate period-authentic illustrations for "The Salon on the Rue Saint-Honoré".

Uses Gemini image generation with downloaded reference paintings as style/character
anchors. Two style anchor images are included in every call for visual consistency.

Usage:
  uv run generate_visuals.py              # dry-run — shows image plan
  uv run generate_visuals.py --test       # generate image #0 only (style check)
  uv run generate_visuals.py --confirm    # generate all remaining images

Features:
  - Test-first workflow: generate one image for style approval before batch
  - Resumable: skips already-generated images
  - Consistent style via shared anchors + detailed style prefix
  - Rate limiting with retry on 429
  - Outputs manifest.json with timestamps for Veo 3 animation
"""

import io
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

# ─── Configuration ───────────────────────────────────────────────────────────

API_KEY = os.environ.get("GOOGLE_API_KEY", "")
MODEL = "gemini-3-pro-image-preview"

REFS_DIR = Path("/Users/dotto/Projects/english/references")
OUTPUT_DIR = Path("/Users/dotto/Projects/english/visuals")

# Two paintings included in every call as style anchors:
#  - Lemonnier's salon: warm interior, candlelit, period furniture, group scene
#  - Wright of Derby: dramatic chiaroscuro, candlelight, painterly texture
STYLE_ANCHORS = [
    "10_salon_geoffrin_lemonnier.jpg",
    "18_experiment_airpump_wright.jpg",
]

STYLE_PREFIX = (
    "Museum-quality painting of 18th-century France with vivid narrative "
    "storytelling. Rendered in the luminist style of Albert Bierstadt's "
    "Mount Corcoran: dramatic golden light breaking through atmosphere, "
    "luminous haze, breathtaking depth, smooth radiant gradients from "
    "brilliant highlights to rich shadow. Warm palette of amber, gold, "
    "honey, deep umber, and soft blue-grey. Interior scenes glow with "
    "candlelight and firelight diffused through hazy air — light itself "
    "is a character. Exterior scenes have epic atmospheric perspective "
    "with golden-hour luminosity. Period-authentic 1750s–1790s French "
    "costume and architecture in exquisite detail. Every face tells a "
    "story — expressive, psychologically rich, full of life. Clean edges "
    "between subjects with clear foreground/background depth separation. "
    "16:9 cinematic widescreen composition. No canvas texture, no "
    "craquelure, no grain — clean high-resolution luminous render."
)

# Max reference images per call (style anchors + scene refs)
MAX_REFS_PER_CALL = 6

# Reference shortname → actual filename in references/
REF_FILES = {
    "01_geoffrin":          "01_geoffrin_loir.jpg",
    "02_diderot":           "02_diderot_vanloo.jpg",
    "03_dalembert":         "03_dalembert_latour.jpg",
    "05_rousseau_ramsay":   "05_rousseau_ramsay.jpg",
    "06_dudeffand":         "06_dudeffand_carmontelle.jpg",
    "07_voltaire_houdon":   "07_voltaire_houdon.jpg",
    "08_franklin":          "08_franklin_duplessis.jpg",
    "09_condorcet":         "09_condorcet.png",
    "10_salon_geoffrin":    "10_salon_geoffrin_lemonnier.jpg",
    "11_bastille_houel":    "11_bastille_houel.jpg",
    "12_pont_neuf":         "12_pont_neuf_raguenet.jpg",
    "14_encyclopedie":      "14_encyclopedie_frontispiece.jpg",
    "15_bastille_lallemand": "15_bastille_lallemand.jpg",
    "16_sansculotte_boilly": "16_sansculotte_boilly.jpg",
    "17_marie_antoinette":  "17_marie_antoinette_chemise.jpg",
    "18_wright":            "18_experiment_airpump_wright.jpg",
    "19_voltaire_largilliere": "19_voltaire_largilliere.jpg",
    "23_dholbach":          "23_dholbach.jpg",
    "24_lespinasse":        "24_lespinasse.jpg",
    "25_hameau_reine":      "25_hameau_reine.jpg",
    "26_david_tennis_court": "26_david_tennis_court.jpg",
}


# ─── Image specification ─────────────────────────────────────────────────────

@dataclass
class ImageSpec:
    index: int
    name: str           # Short filename (without extension)
    timestamp: str      # Approximate position in audiobook
    chapter: str        # Chapter/part label
    prompt: str         # Scene description (style prefix added automatically)
    refs: list[str] = field(default_factory=list)  # Reference shortnames
    skip_anchors: bool = False  # True for non-period-style images


IMAGES: list[ImageSpec] = [
    # ── Title Card ──
    ImageSpec(0, "title_empty_salon", "00:00", "Title Card",
        "Empty salon interior: fauteuils arranged in a circle around a marble "
        "fireplace. Crystal chandelier overhead. A Boucher painting on the wall. "
        "Golden candlelight fills the room. The composition leaves open space in "
        "the center for title text overlay. No people present.",
        ["10_salon_geoffrin", "18_wright"]),

    # ── Part I — A Letter of Introduction ──
    ImageSpec(1, "pont_neuf_arrival", "00:05", "Part I",
        "A young woman in modest provincial clothing walking across the Pont "
        "Neuf toward the viewer on a blustery March day. Behind her, the Paris "
        "skyline — spires, rooftops, the Seine far below. The bridge is busy: "
        "pedestrians on foot, a horse-drawn carriage heading away from us with "
        "the horse at the front pulling it forward (horses only at the front "
        "of the carriage, NOT behind it). Grey overcast sky with dramatic "
        "hints of golden light breaking through clouds. She clutches a letter "
        "in one hand, her hair and dress blowing in the wind.",
        ["12_pont_neuf"]),

    ImageSpec(2, "paris_street_chaos", "02:30", "Part I",
        "A bustling Paris street scene along the Seine: street criers hawking "
        "their wares, coachmen navigating narrow lanes, flower sellers with "
        "baskets, ragged urchins darting between legs, porters carrying loads, "
        "bouquinistes at their stalls along the river wall. Vivid street life, "
        "crowded composition, earthy tones.",
        ["12_pont_neuf"]),

    ImageSpec(3, "geoffrin_greeting", "05:00", "Part I",
        "Interior of Madame Geoffrin's salon: a stout older woman in dove-grey "
        "silk (Geoffrin) warmly greets a younger woman at the doorway. Behind "
        "them the candlelit room glows — fauteuils arranged in conversation "
        "groups, a marble fireplace, paintings on panelled walls, crystal "
        "chandelier. Intimate and welcoming atmosphere.",
        ["10_salon_geoffrin", "01_geoffrin"]),

    # ── Part II — The Great Work ──
    ImageSpec(4, "diderot_holding_forth", "07:30", "Part II",
        "Diderot holding forth in the salon: a large animated man in a "
        "blue-grey robe gesturing passionately with both hands as he speaks. "
        "Rapt listeners sit around him in fauteuils — some leaning forward, "
        "others with knowing smiles. Candlelight catches his expressive face. "
        "Books and papers scattered nearby.",
        ["02_diderot", "10_salon_geoffrin"]),

    ImageSpec(5, "dalembert_at_desk", "09:30", "Part II",
        "D'Alembert alone in his modest study: a slight, wry-looking man "
        "seated at a cluttered desk with quill in hand. A terrestrial globe, "
        "scattered mathematical papers covered in equations, an inkwell. A "
        "single candle illuminates his face and work. Quiet scholarly "
        "concentration. Spare, unadorned room.",
        ["03_dalembert"]),

    ImageSpec(6, "encyclopedie_folio", "12:00", "Part II",
        "Close view of an open Encyclopédie folio on a reading stand: "
        "beautifully engraved plates visible on the pages — technical "
        "diagrams of machinery and crafts. Warm candlelight falls across "
        "the pages. A quill and inkwell sit beside the volume. The leather "
        "binding and gilt edges catch the light. Still-life composition.",
        ["14_encyclopedie"]),

    # ── Part III — The Rupture ──
    ImageSpec(7, "julie_and_marguerite", "14:00", "Part III",
        "Two women on a settee by the fireplace in intimate conversation: "
        "one younger woman (Julie) confiding earnestly, leaning forward; the "
        "other (Marguerite) listening intently with an expression of deep "
        "concern. Firelight flickers across their faces. The rest of the salon "
        "is dimly visible behind them. Close, warm composition.",
        ["24_lespinasse"]),

    ImageSpec(8, "rousseau_outsider", "16:00", "Part III",
        "Rousseau standing apart from a salon gathering: a brooding man in "
        "an exotic Armenian caftan and fur cap, positioned at the edge of the "
        "room while elegantly dressed guests converse in groups behind him. "
        "His expression is wary and intense. He is visibly an outsider — "
        "different clothing, different bearing. Dramatic side-lighting.",
        ["05_rousseau_ramsay", "10_salon_geoffrin"]),

    ImageSpec(9, "rupture_diderot_rousseau", "18:00", "Part III",
        "Two men turning away from each other in the center of a salon: one "
        "(Rousseau) passionate and agitated in Armenian dress, the other "
        "(Diderot) controlled but pained in his blue-grey robe. Salon guests "
        "watch in uncomfortable silence from the periphery. The space between "
        "the two men is charged and empty. Dramatic tension.",
        ["05_rousseau_ramsay", "02_diderot"]),

    # ── Part IV — Café de l'Europe ──
    ImageSpec(10, "grand_dinner_holbach", "20:00", "Part IV",
        "A grand dinner party at d'Holbach's table: a long table seating a "
        "dozen guests with lavish food, wine bottles, silver candelabra. "
        "Animated philosophical debate — men gesturing, laughing, arguing. "
        "One woman visible among the men. Rich warm light from multiple "
        "candelabra. Abundance and intellectual energy.",
        ["23_dholbach", "10_salon_geoffrin"]),

    ImageSpec(11, "hume_atheists", "22:30", "Part IV",
        "David Hume with a look of startled surprise at a dinner table as "
        "d'Holbach (the host) counts on his fingers, explaining something "
        "provocative. Other diners around them are laughing heartily. Wine "
        "glasses raised. Candlelit dinner scene, convivial but shocking. "
        "Hume's round face registers genuine amazement.",
        ["23_dholbach"]),

    # ── Part V — Words as Weapons ──
    ImageSpec(12, "voltaire_ferney", "25:00", "Part V",
        "Voltaire at his desk in Ferney: a skeletal old man with piercing, "
        "mischievous eyes, writing furiously with a quill. He wears a "
        "dressing gown and nightcap. Through the window behind him, the "
        "Swiss mountains are visible. Papers, books, and pamphlets pile "
        "around him. A sardonic half-smile. Sharp, hawk-like features.",
        ["07_voltaire_houdon", "19_voltaire_largilliere"]),

    ImageSpec(13, "salon_at_louvre", "27:00", "Part V",
        "The Salon exhibition at the Louvre: paintings hung floor to ceiling "
        "on crowded walls. In the foreground center, a large man in a "
        "blue-grey robe (Diderot) stands with his back partly to us, "
        "scribbling notes in a small book while studying a large canvas at "
        "eye level. He is the clear focal point — larger and closer than "
        "the other well-dressed visitors who mill about behind him. Natural "
        "light from tall windows illuminates the gallery receding into depth.",
        ["02_diderot"]),

    ImageSpec(14, "opera_war", "29:00", "Part V",
        "Two factions of Parisian society arguing passionately in an opera "
        "theater box: powdered wigs askew, fans waving, fingers pointing, "
        "faces flushed with indignation. The opera stage is blurred in the "
        "background. Red velvet, gold ornament, candlelit theater. "
        "Comic intensity — a battle of taste.",
        ["10_salon_geoffrin"]),

    # ── Part VI — Kingdom of the Blind ──
    ImageSpec(15, "dudeffand_blind", "31:00", "Part VI",
        "Madame du Deffand in her darkened chamber: a blind elderly woman "
        "gripping the armrests of her chair, her sightless face turned "
        "toward a sound — an expression of sharp intelligence mixed with "
        "betrayal and bitterness. The room is almost completely dark, "
        "lit only by a single candle far away. Claustrophobic intimacy.",
        ["06_dudeffand"]),

    ImageSpec(16, "julie_new_salon", "33:30", "Part VI",
        "Julie de Lespinasse's new salon: a modest but warm room with "
        "simple furnishings. An animated young woman (Julie) draws out "
        "a shy, serious young man (Condorcet) in conversation, her hand "
        "gesturing encouragingly. Other guests arranged informally — "
        "some on cushions, some standing. Intimate, egalitarian atmosphere. "
        "Warm firelight.",
        ["24_lespinasse", "09_condorcet"]),

    ImageSpec(17, "julie_deathbed", "36:00", "Part VI",
        "A deathbed scene: a wasting young woman (Julie) lies in a narrow "
        "bed, her face pale and drawn. D'Alembert sits at the bedside, "
        "holding her hand, his face creased with grief. A single candle "
        "casts deep shadows. The room is dim, spare. Profound sorrow. "
        "Rembrandt-like intimacy in the shadows.",
        ["03_dalembert", "24_lespinasse"]),

    # ── Part VII — Old World Meets the New ──
    ImageSpec(18, "franklin_paris", "38:00", "Part VII",
        "Benjamin Franklin in a Parisian salon: a stout older man, "
        "completely bald on top with long grey hair at the sides, wearing "
        "small round spectacles, a plain dark-brown wool coat, and a "
        "simple fur cap. No wig, no powder, no lace. He stands calmly "
        "surrounded by French aristocrats in elaborate powdered wigs, "
        "embroidered silk coats, and lace cravats — the visual contrast "
        "is extreme. He is the simplest figure in the most ornate room. "
        "Warm golden salon interior.",
        ["08_franklin"]),

    ImageSpec(19, "franklin_voltaire_embrace", "40:00", "Part VII",
        "Franklin and Voltaire embracing at the Academy of Sciences: two "
        "old men — one stout and plain (Franklin), one skeletal and sharp "
        "(Voltaire) — clasping each other while a crowd of academicians "
        "watches with emotion. Light streams through tall windows. A "
        "historic, iconic moment. Crowd surrounds them.",
        ["08_franklin", "07_voltaire_houdon"]),

    ImageSpec(20, "voltaire_funeral", "42:00", "Part VII",
        "Voltaire's funeral cortège through Paris at twilight: a solemn "
        "procession with torches and a draped carriage moving through "
        "narrow streets. Crowds line the route and watch from windows. "
        "Torch smoke drifts upward. Purple-grey twilight sky above "
        "rooftops. Both mourning and celebration in the faces.",
        ["19_voltaire_largilliere", "12_pont_neuf"]),

    # ── Part VIII — The Gathering Storm ──
    ImageSpec(21, "hameau_de_la_reine", "44:00", "Part VIII",
        "The Hameau de la Reine at Versailles: thatched-roof cottages "
        "with absurdly manicured gardens and ornamental farm buildings. "
        "Marie Antoinette in a simple white muslin dress playing at "
        "pastoral life. Picturesque but artificial — luxury pretending "
        "to be rustic. Bright daylight, green gardens, ironic beauty.",
        ["25_hameau_reine", "17_marie_antoinette"]),

    ImageSpec(22, "bread_crisis", "46:00", "Part VIII",
        "A long queue of gaunt, ragged people waiting outside a Parisian "
        "boulangerie in winter: hollow cheeks, threadbare clothing, "
        "desperate eyes. Armed soldiers stand guard nearby. Dark overcast "
        "sky. The shop window shows nearly empty shelves. Frost on "
        "cobblestones. Desperation and simmering anger in the crowd. "
        "All text and signage must be in French. No English words.",
        ["12_pont_neuf"]),

    ImageSpec(23, "frozen_seine", "48:00", "Part VIII",
        "The frozen Seine in winter 1788–89: people walking and "
        "gathering on the thick ice. Fires burning on the riverbanks "
        "for warmth. Notre-Dame cathedral looms in the background "
        "through grey mist. A bleak, extraordinary scene — the river "
        "itself has stopped. Cold blue-grey tones with orange firelight.",
        ["12_pont_neuf"]),

    # ── Part IX — Fall of the Bastille ──
    ImageSpec(24, "tennis_court_oath", "49:30", "Part IX",
        "The Tennis Court Oath: deputies packed into a bare indoor "
        "tennis court, arms raised in solemn oath. Wind blows through "
        "open windows, billowing curtains. One man stands on a table "
        "leading the oath. Intense faces, dramatic gestures. Raw, "
        "improvised dignity in a plain space.",
        ["26_david_tennis_court"]),

    ImageSpec(25, "bastille_storming", "51:30", "Part IX",
        "The storming of the Bastille: smoke and cannon fire, a surging "
        "crowd with pikes, muskets, and improvised weapons pressing "
        "toward the medieval fortress. The drawbridge is down. Chaos, "
        "smoke, determination. The fortress towers loom above. "
        "A moment of violent transformation.",
        ["11_bastille_houel", "15_bastille_lallemand"]),

    ImageSpec(26, "marguerite_at_window", "53:00", "Part IX",
        "An elderly woman (Marguerite) silhouetted at a tall window, "
        "looking out over eastern Paris. Smoke rises from the direction "
        "of the Bastille in the distance. Her posture is still, "
        "contemplative — she has seen the world she knew being unmade. "
        "Interior shadow against the bright, smoke-hazed sky outside.",
        ["11_bastille_houel"]),

    # ── Part X — What Endured ──
    ImageSpec(27, "the_terror_tumbril", "55:30", "Part X",
        "A tumbril (open cart) rolling through a Paris street during "
        "the Terror: sans-culottes in red phrygian caps and tricolor "
        "cockades line the route. Grim faces. The cart carries condemned "
        "figures. Revolutionary banners and pikes visible. Overcast sky. "
        "A city turned judge and executioner.",
        ["16_sansculotte_boilly"]),

    ImageSpec(28, "empty_salon_end", "57:30", "Part X",
        "The same salon from the title card, now abandoned: dust covers "
        "the fauteuils, cobwebs on the chandelier, paintings askew on "
        "the walls. A single guttering candle is about to go out. "
        "Pale light through shuttered windows. The room remembers what "
        "it once held. Melancholy and silence. Dust motes in the air.",
        ["10_salon_geoffrin", "18_wright"]),

    ImageSpec(29, "ideas_endured", "59:00", "Part X",
        "A modern university library or reading room bathed in warm "
        "golden sunlight streaming through tall windows. On a prominent "
        "table in the foreground, an old leather-bound volume of the "
        "Encyclopédie lies open beside modern books and a laptop. A "
        "framed copy of the Déclaration des droits de l'homme hangs on "
        "the wall. Young students study in the background. The warm "
        "Bierstadt-like golden light connects past to present — these "
        "ideas survived. Contemporary setting, hopeful, luminous.",
        [], skip_anchors=True),
]


# ─── Helpers ─────────────────────────────────────────────────────────────────

def load_reference(filename: str, max_edge: int = 1024) -> Image.Image:
    """Load a reference image, resized to fit within max_edge pixels."""
    path = REFS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Reference not found: {path}")
    img = Image.open(path)
    img.thumbnail((max_edge, max_edge), Image.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img


def output_path(spec: ImageSpec) -> Path:
    return OUTPUT_DIR / f"{spec.index:02d}_{spec.name}.png"


def build_contents(spec: ImageSpec, anchor_images: list[Image.Image]) -> list:
    """Build the contents list for a generate_content call."""
    parts: list = []

    # Style anchors (unless explicitly skipped)
    if not spec.skip_anchors and anchor_images:
        parts.append(
            "STYLE REFERENCE — use the period setting and warm golden "
            "lighting of these paintings, but render with the luminous "
            "atmospheric glow and smooth radiant gradients of Albert "
            "Bierstadt's Mount Corcoran. Light should feel epic and alive:"
        )
        for img in anchor_images:
            parts.append(img)

    # Scene-specific references
    scene_refs = []
    for ref_key in spec.refs:
        filename = REF_FILES.get(ref_key)
        if not filename:
            print(f"    Warning: unknown ref key '{ref_key}'")
            continue
        # Skip if it's already included as a style anchor
        if filename in STYLE_ANCHORS and not spec.skip_anchors:
            continue
        try:
            scene_refs.append(load_reference(filename))
        except FileNotFoundError as e:
            print(f"    Warning: {e}")

    if scene_refs:
        parts.append(
            "CHARACTER/SCENE REFERENCE — use these for accurate faces, "
            "costumes, settings, and architectural details:"
        )
        for img in scene_refs:
            parts.append(img)

    # The generation prompt
    if spec.skip_anchors:
        parts.append(f"Generate this scene:\n\n{spec.prompt}")
    else:
        parts.append(
            f"Generate this scene in the style shown above:\n\n"
            f"{STYLE_PREFIX}\n\n{spec.prompt}"
        )

    return parts


def extract_image(response) -> Image.Image | None:
    """Extract the first image from a Gemini response."""
    if not response.candidates:
        return None
    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            return Image.open(io.BytesIO(part.inline_data.data))
    return None


def generate_with_retry(
    client: genai.Client,
    contents: list,
    config: types.GenerateContentConfig,
    max_retries: int = 3,
) -> Image.Image | None:
    """Call generate_content with retry on 429/5xx errors."""
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=contents,
                config=config,
            )
            img = extract_image(response)
            if img is not None:
                return img
            # Response had no image — log any text
            for part in response.candidates[0].content.parts:
                if part.text:
                    print(f"    Model text: {part.text[:200]}")
            if attempt < max_retries - 1:
                print(f"    No image in response, retrying ({attempt + 1})...")
                time.sleep(2 ** attempt)
        except Exception as e:
            err = str(e)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                wait = 2 ** (attempt + 2)  # 4, 8, 16 seconds
                print(f"    Rate limited, waiting {wait}s...")
                time.sleep(wait)
            elif "500" in err or "503" in err:
                wait = 2 ** (attempt + 1)
                print(f"    Server error, retrying in {wait}s... ({err[:100]})")
                time.sleep(wait)
            else:
                print(f"    Error: {err[:200]}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    return None
    return None


# ─── Main ────────────────────────────────────────────────────────────────────

def generate_image(
    client: genai.Client,
    spec: ImageSpec,
    anchor_images: list[Image.Image],
    config: types.GenerateContentConfig,
) -> bool:
    """Generate a single image. Returns True on success."""
    out = output_path(spec)
    print(f"  [{spec.index:2d}/{len(IMAGES) - 1}] {spec.name} "
          f"({spec.chapter})...", flush=True)

    contents = build_contents(spec, anchor_images)
    img = generate_with_retry(client, contents, config)

    if img is not None:
        img.save(out, "PNG")
        w, h = img.size
        size_kb = out.stat().st_size / 1024
        print(f"    ✓ {w}×{h} ({size_kb:.0f} KB) → {out.name}")
        return True
    else:
        print(f"    ✗ FAILED — no image generated")
        return False


def main():
    if not API_KEY:
        print("Error: GOOGLE_API_KEY not set")
        sys.exit(1)

    test_mode = "--test" in sys.argv
    confirmed = "--confirm" in sys.argv

    # ── Load style anchor images ──
    print("Loading style anchor images...")
    anchor_images = []
    for filename in STYLE_ANCHORS:
        try:
            anchor_images.append(load_reference(filename))
            print(f"  ✓ {filename}")
        except FileNotFoundError as e:
            print(f"  ✗ {e}")
            sys.exit(1)

    # ── Plan output ──
    OUTPUT_DIR.mkdir(exist_ok=True)
    pending: list[int] = []
    existing: list[int] = []

    print(f"\nImage plan: {len(IMAGES)} images → {OUTPUT_DIR}/\n")
    for spec in IMAGES:
        out = output_path(spec)
        done = out.exists() and out.stat().st_size > 1000
        (existing if done else pending).append(spec.index)
        status = "DONE" if done else "pending"
        ref_str = ", ".join(spec.refs) if spec.refs else "none"
        print(f"  {spec.index:2d}. [{status:>7s}]  {spec.timestamp}  "
              f"{spec.name}  refs=[{ref_str}]")

    print(f"\n  Total: {len(IMAGES)} | Done: {len(existing)} | "
          f"Pending: {len(pending)}")

    if not pending:
        print("\nAll images already generated.")

    elif test_mode:
        # ── Test mode: generate only the first pending image ──
        client = genai.Client(api_key=API_KEY)
        config = types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
        )

        test_idx = pending[0]
        spec = IMAGES[test_idx]
        print(f"\n── TEST MODE: generating image #{test_idx} only ──\n")

        ok = generate_image(client, spec, anchor_images, config)
        out = output_path(spec)

        remaining = len(pending) - (1 if ok else 0)
        print(f"\n── Test complete ──")
        if ok:
            print(f"  Review: {out}")
            print(f"  Remaining: {remaining} images")
            print(f"\n  Happy with the style?")
            print(f"    → uv run generate_visuals.py --confirm")
            print(f"  Want to redo this test image?")
            print(f"    → rm {out} && uv run generate_visuals.py --test")
        else:
            print(f"  Test image failed. Check API key and model availability.")
        sys.exit(0)

    elif not confirmed:
        est_cost = len(pending) * 0.14  # ~$0.14 per image at official pricing
        print(f"\n  Estimated cost: ~${est_cost:.2f} "
              f"({len(pending)} images × ~$0.14)")
        print(f"  Or free via AI Studio (50 images/day limit)")
        print(f"\n  Workflow:")
        print(f"    1. uv run generate_visuals.py --test      # style check")
        print(f"    2. uv run generate_visuals.py --confirm   # generate all")
        sys.exit(0)

    else:
        # ── Generate all remaining images ──
        client = genai.Client(api_key=API_KEY)
        config = types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
        )

        print(f"\nGenerating {len(pending)} images...\n")
        success = 0
        failed = 0

        for i in pending:
            spec = IMAGES[i]
            if generate_image(client, spec, anchor_images, config):
                success += 1
            else:
                failed += 1
            # Rate limit: pause between calls
            time.sleep(1.0)

        print(f"\nGeneration complete: {success} succeeded, {failed} failed")

    # ── Write manifest ──
    manifest = []
    for spec in IMAGES:
        out = output_path(spec)
        entry = {
            "index": spec.index,
            "name": spec.name,
            "file": out.name if out.exists() else None,
            "timestamp": spec.timestamp,
            "chapter": spec.chapter,
            "prompt": spec.prompt,
            "refs": spec.refs,
        }
        if out.exists():
            img = Image.open(out)
            entry["width"] = img.size[0]
            entry["height"] = img.size[1]
            entry["size_bytes"] = out.stat().st_size
        manifest.append(entry)

    manifest_path = OUTPUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"\nManifest: {manifest_path}")

    # Summary
    generated = sum(1 for m in manifest if m["file"] is not None)
    print(f"Images:   {generated}/{len(IMAGES)} present in {OUTPUT_DIR}/")
    print("Done!")


if __name__ == "__main__":
    main()
