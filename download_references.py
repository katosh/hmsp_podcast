#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["httpx"]
# ///
"""Download reference images from Wikimedia Commons for visual reference."""

import hashlib
import re
import time
from pathlib import Path
from urllib.parse import unquote

import httpx

REFS_DIR = Path("/Users/dotto/Projects/english/references")
REFS_DIR.mkdir(exist_ok=True)

# Wikimedia Commons File: page URLs → actual image filenames
IMAGES: dict[str, str] = {
    # ── Portraits ──
    "01_geoffrin_loir": "https://commons.wikimedia.org/wiki/File:Marianne_Loir_-_Presumed_Portrait_of_Madame_Geoffrin_(1699-1777).jpg",
    "02_diderot_vanloo": "https://commons.wikimedia.org/wiki/File:Louis-Michel_van_Loo_-_Portrait_of_Denis_Diderot_-_WGA13440.jpg",
    "03_dalembert_latour": "https://commons.wikimedia.org/wiki/File:Maurice_Quentin_de_La_Tour_-_Portrait_de_Jean_Le_Rond_d%27Alembert.jpg",
    "04_rousseau_latour": "https://commons.wikimedia.org/wiki/File:Maurice_Quentin_de_La_Tour_-_Portrait_of_Jean-Jacques_Rousseau_-_WGA12360.jpg",
    "05_rousseau_ramsay": "https://commons.wikimedia.org/wiki/File:Allan_Ramsay_-_Jean-Jacques_Rousseau_(1712-1778)_-_Google_Art_Project.jpg",
    "06_dudeffand_carmontelle": "https://commons.wikimedia.org/wiki/File:Carmontelle_-_Presumed_portrait_of_Madame_du_Deffand.jpg",
    "07_voltaire_houdon": "https://commons.wikimedia.org/wiki/File:Voltaire_by_Jean-Antoine_Houdon_(1778).jpg",
    "08_franklin_duplessis": "https://commons.wikimedia.org/wiki/File:Joseph_Duplessis_-_Portrait_of_Benjamin_Franklin_-_WGA06871.jpg",
    "09_condorcet": "https://commons.wikimedia.org/wiki/File:Nicolas_de_Condorcet.PNG",

    # ── Key Scenes ──
    "10_salon_geoffrin_lemonnier": "https://commons.wikimedia.org/wiki/File:Anicet-Charles-Gabriel_Lemonnier_-_In_the_Salon_of_Madame_Geoffrin_in_1755_-_WGA12652.jpg",
    "11_bastille_houel": "https://commons.wikimedia.org/wiki/File:Prise_de_la_Bastille.jpg",

    # ── Settings ──
    "12_pont_neuf_raguenet": "https://commons.wikimedia.org/wiki/File:Nicolas-Jean-Baptiste_Raguenet,_A_View_of_Paris_from_the_Pont_Neuf_-_Getty_Museum.jpg",
    "13_the_a_langlaise_ollivier": "https://commons.wikimedia.org/wiki/File:Michel_Barth%C3%A9lemy_Ollivier_-_Le_Th%C3%A9_%C3%A0_l%27anglaise_servi_dans_le_salon_des_Quatre-Glaces_au_palais_du_Temple_%C3%A0_Paris_en_1764.jpg",
    "14_encyclopedie_frontispiece": "https://commons.wikimedia.org/wiki/File:Encyclopedie_de_D%27Alembert_et_Diderot_-_Premiere_Page_-_ENC_1-NA5.jpg",
    "15_bastille_lallemand": "https://commons.wikimedia.org/wiki/File:Jean-Baptiste_Lallemand_-_The_Storming_of_the_Bastille.jpg",
    "16_sansculotte_boilly": "https://commons.wikimedia.org/wiki/File:Louis-L%C3%A9opold_Boilly_-_Les_35_t%C3%AAtes_d%27expression_-_Mus%C3%A9e_Cognacq-Jay.jpg",

    # ── Fashion ──
    "17_marie_antoinette_chemise": "https://commons.wikimedia.org/wiki/File:Louise_%C3%89lisabeth_Vig%C3%A9e_Le_Brun_-_Marie-Antoinette_dit_%C2%AB_%C3%A0_la_Rose_%C2%BB_-_Google_Art_Project.jpg",
    "18_experiment_airpump_wright": "https://commons.wikimedia.org/wiki/File:An_Experiment_on_a_Bird_in_the_Air_Pump_by_Joseph_Wright_of_Derby,_1768.jpg",

    # ── Additional portraits ──
    "19_voltaire_largilliere": "https://commons.wikimedia.org/wiki/File:Nicolas_de_Largilli%C3%A8re_-_Portrait_de_Voltaire_(1694-1778)_en_1718_-_P208_-_Mus%C3%A9e_Carnavalet.jpg",
    "20_buffon_drouais": "https://commons.wikimedia.org/wiki/File:Fran%C3%A7ois-Hubert_Drouais_-_Portrait_de_Buffon_(1753).jpg",
    "21_helvetius": "https://commons.wikimedia.org/wiki/File:Claude-Adrien_Helv%C3%A9tius.jpg",
    "22_marmontel": "https://commons.wikimedia.org/wiki/File:Alexander_Roslin_-_Portrait_of_Jean-Fran%C3%A7ois_Marmontel_(1723-1799)_-_Google_Art_Project.jpg",
    "23_dholbach": "https://commons.wikimedia.org/wiki/File:Baron_d%27Holbach.jpg",
    "24_lespinasse": "https://commons.wikimedia.org/wiki/File:Julie_de_Lespinasse.jpg",
    "25_hameau_reine": "https://commons.wikimedia.org/wiki/File:Hameau_de_la_reine_-_Maison_de_la_Reine.jpg",
    "26_david_tennis_court": "https://commons.wikimedia.org/wiki/File:Le_Serment_du_Jeu_de_paume.jpg",
}

USER_AGENT = "VocabStoryRefs/1.0 (github.com/katosh; educational project)"


def wikimedia_image_url(file_page_url: str) -> str | None:
    """Convert a Wikimedia Commons File: page URL to a direct upload URL
    using the standard MD5 hash path convention."""
    match = re.search(r'/wiki/File:(.+)$', file_page_url)
    if not match:
        return None
    filename = unquote(match.group(1)).replace(" ", "_")
    md5 = hashlib.md5(filename.encode()).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/{md5[0]}/{md5[:2]}/{filename}"


def download_with_curl(url: str, dest: Path) -> bool:
    """Download using curl (bypasses httpx 403 issues with Wikimedia)."""
    import subprocess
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
    total = len(IMAGES)
    downloaded = 0
    skipped = 0
    failed = 0

    for label, wiki_url in IMAGES.items():
        # Determine file extension from the wiki URL
        ext_match = re.search(r'\.(jpg|jpeg|png|gif|svg)$', wiki_url, re.IGNORECASE)
        ext = ext_match.group(1).lower() if ext_match else "jpg"
        dest = REFS_DIR / f"{label}.{ext}"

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

        time.sleep(0.5)  # Be polite to Wikimedia

    print(f"\nDone: {downloaded} downloaded, {skipped} skipped, {failed} failed")
    print(f"Images in: {REFS_DIR}")


if __name__ == "__main__":
    main()
