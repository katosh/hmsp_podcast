# Fidelity Review: Visual Plan vs. Source Text

**Story:** The Eternal City's Twilight
**Reviewer:** Production fidelity audit
**Date:** 2026-02-14

---

## Image-by-Image Fidelity Notes

Only images with flagged issues are listed below. Images not mentioned passed fidelity checks.

### Image 0 — `title_twilight_forum`

**Minor issue: time of day.** The image is described as "Roman Forum at dusk." The text's cold open does not specify a time of day — it simply describes bronze coins fused into marble, green stains visible in the stone. "Dusk" is an artistic choice that works thematically (it mirrors the title "Twilight"), but it should be noted that the text itself is time-neutral. **Acceptable as artistic license.**

### Image 1 — `cold_open_melted_coins`

**Good.** Accurately captures "bronze coins lie fused into marble — melted in a fire set seventeen centuries ago, their green stains still visible in the stone." No issues.

### Image 2 — `rome_panoramic_zenith`

**Missing detail: the velarium.** The text vividly describes "a retractable canvas awning — the velarium, operated by a thousand sailors from the naval base at Misenum" shading the Colosseum. The panoramic Rome image should show the velarium rigged over the Colosseum (the reference table lists `colosseum_exterior` with note "velarium rigging," but the image description itself does not mention it). Recommend adding "velarium rigged over Colosseum" to the prompt.

**Missing detail: Trajan's Column.** The text describes the column at length (38 meters, 2,662 figures, the Ulpian Library). The reference table notes `trajans_column` as "Part I — background" but the image description doesn't mention it. Add to the panoramic composition.

### Image 3 — `pantheon_interior_light`

**Minor inaccuracy: "rain of light."** The text describes the oculus allowing actual rain to fall through ("rain fell through and lambent light moved across the coffered ceiling like a sundial measuring the hours of empire"). The image should show the beam of light moving sundial-like across the coffers, not literal rain. The phrase "rain of light" might be misread by an image generator as rain rather than a moving shaft of sunlight. Recommend clarifying: "shaft of light from oculus sweeping across coffered ceiling like a sundial."

### Image 4 — `trade_abundance`

**Missing textual details.** The text specifies "Silk from Cathay, spices from Arabia, fruit from the Nile," "pepper and cinnamon and pearls," and ships riding "the Indian Ocean monsoons." The image prompt mentions "silk bales, spice jars, Egyptian granite columns" — good, but consider adding pearls and emphasizing the scale ("so many merchant ships arrived every hour"). The text also mentions Pliny's grumbling about "one hundred million sestertii" draining eastward, which could be hinted at with eastern-styled merchants.

### Image 5 — `marcus_meditations_tent`

**FIDELITY ERROR: "fur cloak" vs. "rough Greek cloak of a philosopher."** The text is explicit that at age twelve Marcus "donned the rough Greek cloak of a philosopher" — this is a defining character detail about his asceticism. The visual plan describes him in a "fur cloak," which contradicts the text and substitutes a generic military garment for the philosophically significant Greek tribon/pallium. The text does say he was writing "in campaign tents by guttering lamplight on the banks of the Danube, at a place he noted as 'among the Quadi, at the Gran'" — so a rough Greek philosopher's cloak worn over or instead of military gear in a campaign tent is what the text demands.

**Minor issue: "wax tablet."** The text says "scrawled in campaign tents" but doesn't specify the medium. Wax tablets are plausible for notes but the Meditations as we have them suggest papyrus or parchment. This is an acceptable artistic choice.

### Image 6 — `antonine_plague_danube`

**Good but incomplete.** The Column of Marcus Aurelius "in inset/dream" is a creative solution. However, the text specifically describes the Rain Miracle: "a sudden downpour saved the Twelfth Legion Fulminata from annihilation" — the image focuses on plague and crisis but doesn't capture this miracle scene, which is specifically said to be "immortalized in spiraling relief on the Column." Consider whether the inset should show the rain miracle panel specifically, not just the column generically.

**Missing character detail.** The text mentions the death of Lucius Verus from plague in January 169 ("leaving Marcus to bear the weight of empire alone"). This emotional beat — Marcus suddenly alone — could inform the tone of this image.

### Image 7 — `marcus_equestrian_moonlight`

**Ambiguity needs resolution.** The prompt says "The gilded equestrian statue in moonlight, OR Marcus's deathbed at Vindobona." These are very different images. The text provides a vivid deathbed scene: asked for the watchword on his final night, he replied "go to the rising sun; I am already setting." The equestrian statue text says it was "mistaken for Constantine" by medieval Christians — a "beautiful irony." Recommend choosing the deathbed scene for narrative impact, with the equestrian statue reserved for reference context.

**Text detail about the statue.** The text says "over four meters tall, cast by the lost-wax method, now preserved in the Capitoline Museums with a replica standing in the piazza." If the moonlight statue option is chosen, it should be shown in the piazza (the replica), or in the museum (the original) — not in an anachronistic Roman-era setting.

### Image 8 — `commodus_arena`

**Conflation of multiple events into one image.** The text describes several distinct arena episodes:
1. Fighting as a left-handed secutor (735 contests)
2. Slaughtering ostriches with crescent-headed arrows (separate from secutor fights)
3. Approaching senators with the severed ostrich head in his LEFT hand, bloody sword in RIGHT hand, "grinning, wagging his head"
4. Clubbing lashed-together amputees pretending they were giants

The image prompt combines "crescent arrows, dead ostriches, senators in mortified silence, ostrich head in hand" — this conflates the arrow-shooting and the head-carrying intimidation. The crescent-headed arrows were for shooting ostriches at range; the decapitation and approach to senators was a separate, more intimate horror.

**Specific hand error risk.** The text is precise: "severed head in his LEFT hand, his bloody sword raised in his RIGHT." Image generators may reverse this. The prompt should explicitly specify left-hand head, right-hand sword, and note that Commodus was a left-handed fighter.

### Image 9 — `commodus_hercules_bust`

**Good fidelity.** Matches text well: "lion skin, club, golden apples, kneeling Amazons, celestial globe."

**Missing detail: club hand.** The text says "holding the club of Hercules in his RIGHT hand and the golden apples of the Hesperides in his LEFT." The prompt should specify hands to avoid reversal (especially given that Commodus was left-handed in the arena — the bust's hand arrangement may be deliberate artistic commentary).

**Missing detail: underground discovery.** The text says "discovered in 1874 in the underground chambers of the Horti Lamiani." The dramatic lighting implied in the prompt ("lit dramatically") could reference this underground discovery context.

### Image 10 — `commodus_assassination`

**Good.** "Bath chamber or bedchamber" correctly captures the textual ambiguity (Herodian says bed, other sources say bath). "Narcissus the wrestler looming" is accurate. "Poison chalice" works as a visual shorthand for Marcia's poisoning.

**Missing detail:** The text says it was "New Year's Eve" (December 31, 192 AD), and that Commodus was "in a drunken, poison-weakened stupor." The prompt's "flickering oil lamps" captures the mood but could add celebratory elements (wine vessels, the festive date) to ground the scene temporally.

### Image 11 — `valerian_before_shapur`

**Good fidelity to the archaeological source.** "Shapur on horseback, Valerian grasped by wrist, Philip kneeling" matches the text's description precisely: "Philip the Arab kneeling in supplication, Valerian grasped by the wrist and dragged into captivity, the Great King of Persia on horseback towering above them both."

**Missing textual detail: location.** The text says the relief is "directly beneath the tombs of the Achaemenid kings" at Naqsh-e Rostam — this spatial relationship (the Achaemenid rock-cut tombs ABOVE the Sassanid relief) is described as "a deliberate act of dynastic appropriation." The image prompt should include the Achaemenid tombs visible above the relief to capture this crucial detail.

**Missing dimension.** The text specifies "eleven meters wide and five meters high." Including scale figures (or indicating the monumental scale) would help.

### Image 12 — `crisis_collapse`

**Good composite approach.** "Debased coins scattered, empty market stalls, distant funeral pyres, a soldier biting a coin" captures many textual details. The coin-biting detail is excellent (text: "Soldiers bit their coins to test them; if the silver flaked away to reveal base metal beneath, the payment was worthless").

**Missing vivid details.** The text also describes:
- "agri deserti, deserted fields" — abandoned farmland
- The Gallic Empire with its own senate and mints
- Zenobia's Palmyra (mentioned in text but no image dedicated to her)
- Aurelian parading Zenobia "in golden chains"
- 26 claimants, heads on pikes (Maximinus Thrax's head sent to Rome on a pike)

These could enrich the composite.

### Image 13 — `aurelian_walls_rising`

**Minor inaccuracy: "built by citizens."** The text says: "built not by soldiers, for none could be spared, but by the citizens themselves." The prompt correctly says "citizens" but should emphasize this is unusual — civilians doing military construction work out of desperation. The text frames this as a dramatic revelation: "That Rome should need walls after six centuries without them was itself an admission that the Pax Romana was finished."

### Image 14 — `diocletian_accession`

**Good.** "Hill outside Nicomedia: soldiers saluting, purple draped over Diocles, sword drawn, Aper's body at his feet" is accurate. Text: "personally drove his sword through Aper before the assembled troops."

**Character sheet issue: "freedman's son."** The visual plan's character table calls Diocletian a "freedman's son." The text says "the son of a scribe, or perhaps a freedman of a senator named Anullinus" — meaning Diocletian's FATHER may have been a freedman, or a scribe. The text is uncertain about which. This is a minor pedantic point but the character sheet should reflect the ambiguity rather than stating it definitively.

### Image 15 — `tetrarchs_persecution`

**Good concept but check Tetrarchs sculpture depiction.** The text is specific: the sculpture is "embedded in the corner of the facade of Saint Mark's Basilica in Venice" — not freestanding. The split composition should show the sculpture as it actually appears: partially embedded in the building corner. This is a key archaeological accuracy point.

**Additional Tetrarchs detail.** The text mentions "one figure was missing part of its foot" and the porphyry heel recovered in 1965 from beneath the Bodrum Mosque. This level of detail probably doesn't need to be in the image, but the sculpture should show the missing foot for accuracy.

**Burning church detail.** The text is very specific about the Nicomedia church destruction: "the prefect, together with tribunes and treasury officers, arrived at the great church of Nicomedia, which stood within sight of Diocletian's own palace." The image should show the church's proximity to the palace. Also: "the Praetorian Guard leveled that very lofty edifice with the ground in a matter of hours" — this was demolition, not just burning (though scriptures were burned).

### Image 16 — `split_palace_cabbages`

**Good fidelity.** Matches text: vast palace on the Dalmatian coast, peristyle, retired emperor with cabbages.

**Missing textual details.** The text specifies: "two hundred and fourteen meters by one hundred and seventy-five, modeled on a Roman military camp, its walls rising twenty-two meters above the Adriatic, its four gates named for gold, silver, iron, and bronze, its octagonal mausoleum destined to become one of the oldest Catholic cathedrals still in use." The prompt could mention the military-camp layout, the Adriatic setting, and the monumental walls to convey scale.

**The cabbage quote.** The text's great line — "if you could see the cabbages raised by our own hands at Salonae, you would never judge that a temptation" — should inform the tone: wry humor, not mere pastoral calm.

### Image 17 — `milvian_bridge_battle`

**FIDELITY ERROR: chi-rho vs. cross.** The prompt correctly says "chi-rho on shields" — this matches the earliest source (Lactantius): "mark his soldiers' shields with a heavenly sign — the chi-rho." Good. However, note that Eusebius's later version describes "a cross of light blazing above the sun." The image should strictly use chi-rho on shields per the earlier account, NOT a cross in the sky, which is the later embellishment.

**Structural detail.** The text distinguishes between a pontoon bridge (which collapsed: "The pontoon bridge collapsed under the weight of the retreating soldiers") and the stone Milvian Bridge ("The stone Milvian Bridge still stands today"). The prompt says "pontoon collapsing, stone bridge in background" — this is correct. Ensure the image generator understands there are TWO bridges.

**Missing detail: Maxentius's fate.** "Maxentius himself was thrown into the river and drowned under the weight of his armor; his body was fished out the next day, decapitated, and his head mounted on a lance." This could be hinted at in the image (soldiers falling into the Tiber, weighted by armor).

### Image 18 — `council_of_nicaea`

**Good.** "~300 bishops in white, Constantine on low golden seat, heated theological debate" matches the text. The text says "a small golden seat — reportedly set lower than the bishops' chairs — a calculated display of deference." The prompt captures "low golden seat."

**Missing detail: eastern predominance.** The text says "the vast majority from eastern provinces, the Bishop of Rome sending only two presbyters as legates." The bishops should appear predominantly eastern in dress and appearance.

### Image 19 — `constantinople_founding`

**Good fidelity.** "Porphyry column with Apollo/Constantine statue, Golden Horn, harbors, walls" matches text: "its Forum crowned with a great porphyry column topped by a statue of Constantine himself depicted as Apollo, the sun god, with a radiate crown."

**Missing detail: plundered statuary.** The text says "its colonnades and public spaces adorned with plundered statuary gathered from across the ancient world." The cityscape should show this eclectic mix of looted art.

### Image 20 — `huns_steppe`

**Good.** "Composite bows, scored cheeks, squat and powerful, steppe grassland, dust cloud" matches Ammianus's description in the text: "their cheeks were deeply scored with iron from their very birth," "squat, powerful," composite bows of "fifty-five inches of layered wood, horn, and sinew stiffened with bone."

**Missing details.** The text adds: "eating, drinking, sleeping, even conducting diplomacy from horseback," "the half-raw flesh of any animal, which they warmed by placing it between their thighs and the backs of their horses," and "beardless." The prompt should specify "beardless" — this is a distinctive visual trait that contrasts with typical barbarian depictions.

### Image 21 — `danube_crossing_refugees`

**Good fidelity.** "Mothers clutching infants, wagons, cattle, Roman sentries weighing grain with theatrical indifference" closely follows the text.

**Fritigern placement concern.** The character sheet shows Fritigern in this image, but the text's Danube crossing narrative focuses on anonymous refugees. Fritigern's first vivid scene is at Lupicinus's banquet at Marcianople — "the Roman commander — reclining at the prodigal table amid noisy entertainments, drowsy and half drunk — had their bodyguards killed. Fritigern... walked out of the dining hall." There is NO dedicated image for this dramatic banquet scene, which is a significant omission (see Missing Visual Moments below).

**Missing detail: dog meat.** The text specifies that Romans sold "dog meat at exorbitant prices, demanding Gothic children as slaves in exchange for paltry rations." This horrifying detail could be hinted at visually.

### Image 22 — `adrianople_rout`

**Good battle depiction.** "Gothic cavalry charge from hills, Roman infantry compressed, dust blotting sky" matches the text well.

**Missing character: Valens.** The prompt says "Valens lost in chaos" but the character table lists Valens as appearing at Adrianople. The text says "Valens fell; his body was never recovered, presumably consumed in the conflagration when Goths set fire to the peasant farmhouse where wounded Romans had taken shelter." Consider showing the burning farmhouse — "An emperor, burning to death in a hovel" is one of the text's most devastating images.

**Fritigern character sheet issue.** Fritigern is listed in this image's character sheets, but the text doesn't describe Fritigern personally at Adrianople — it describes the battle tactically. The key Gothic figure at Adrianople is the cavalry under Alatheus and Saphrax, not Fritigern per se. Fritigern was "playing for time — sending envoys to propose peace terms" — he's a diplomatic figure in this scene, not a charging warrior.

### Image 23 — `porta_salaria_breach`

**Time of day issue.** The prompt says "at night." The text does not specify the time of the breach. The text says it happened on "August 24, 410 AD" but doesn't indicate night. The Procopius account about the 300 youths as fake slaves attacking the guards could work either at dawn or night. This is acceptable artistic license but worth noting.

**Missing detail: the 300 youths.** The text specifically describes: "three hundred youths of good birth and valor had entered Rome disguised as slaves presented to unsuspecting senators; at a prearranged signal, they fell upon the guards at the Salarian Gate, killed them, and threw open the doors." This is the MECHANISM of the breach — disguised youths opening the gate from inside — but the image shows "Visigoths pouring through" as if it were a simple military breach. The ruse is a key narrative detail.

**Alaric as Arian Christian.** The text emphasizes Alaric's order that "the basilicas of Saint Peter and Saint Paul designated as sanctuaries." This Christian restraint is not captured in the breach image. Consider: Gothic soldiers escorting sacred vessels "back to Saint Peter's in solemn procession through streets still echoing with the chaos of plunder" — this juxtaposition is one of the text's most striking images and is completely absent from the visual plan.

### Image 24 — `forum_fire_melted_coins`

**Good.** Directly matches text: "the fire in the Basilica Aemilia burned so hot that bronze coins... melted into the marble pavement." The detail about coins "dated to the reign of Priscus Attalus" is in the text and could be noted.

**Bookend function.** This image nicely mirrors image 0/1 (the same coins, the same stains, now shown in the moment of creation). Good structural choice.

### Image 25 — `vandal_sack_menorah`

**Good.** "Vandals carrying the golden menorah to ships at the Tiber mouth, gilded bronze tiles stripped from temple roof" matches text.

**Missing details from Vandal sack.** The text includes:
- "Maximus, attempting to flee, was stoned to death by a Roman mob; his body was dragged through the streets and thrown into the Tiber"
- Pope Leo I meeting Genseric outside the walls
- "taking the empress Eudoxia and her two daughters as hostages"
- The menorah's further journey: "from Rome to Carthage, from Carthage to Constantinople... and from Constantinople, by Justinian's command, back at last to Jerusalem"

The Arch of Titus reference is good — the text says "the sacred vessels depicted on the Arch of Titus that still stands in the Forum."

### Image 26 — `romulus_augustulus_abdication`

**Good fidelity.** "Boy emperor in oversized purple before the Senate at Ravenna, removing the diadem, regalia on a cushion" matches the text's "fainthearted and bewildered" boy removing the purple.

**Missing poignant detail.** The text says his name "seemed a cruel joke of history, combining the founder of the city with the founder of the Empire, then diminishing both with the contemptuous diminutive 'Augustulus,' the little Augustus." The oversized purple captures this diminishment well.

**Missing detail: Odoacer.** The text names the deposer — "a Germanic chieftain named Odoacer" — but the image focuses on the boy. Consider whether Odoacer should be visible, or whether the focus on the isolated boy is the stronger choice. The text's emphasis is on anticlimax, which the boy-alone framing supports.

### Image 27 — `campo_vaccino`

**Good.** "Lime kilns consuming marble, livestock grazing among toppled columns, vegetables in shadow of arches" matches text: "the Roman Forum itself became the Campo Vaccino, a cattle pasture where lime kilns consumed ancient marble... while livestock grazed among toppled columns and farmers grew vegetables in the shadow of triumphal arches."

### Image 28 — `hagia_sophia_light`

**Good.** "Pendentive dome, light flooding through 40 arched windows, gold mosaics" matches text: "its pendentive dome soaring fifty-five meters above a nave flooded with light through forty arched windows, the largest enclosed interior space in the world."

**Missing context: Theodosian Walls.** The reference table lists `theodosian_walls` as background for this image. The text describes them as "six and a half kilometers of triple fortification stretching from the Golden Horn to the Sea of Marmara, stood essentially unbreached for a thousand years." The image name focuses on Hagia Sophia interior, so the walls would need to be in a separate exterior shot or established context.

### Image 29 — `palimpsest_closing`

**Reference image mismatch.** The reference listed is `codex_argenteus` — but the Codex Argenteus is a Gothic Bible translation (silver and gold ink on purple vellum), NOT a palimpsest. A palimpsest is "a manuscript page that has been written on, scraped clean, and written on again — yet traces of the original text remain visible beneath the new." The Codex Argenteus is a specific single-layer manuscript. The image should reference an actual palimpsest (e.g., the Archimedes Palimpsest, or a generic medieval palimpsest) rather than the Codex Argenteus.

The Codex Argenteus reference would be more appropriate for a Part VII image about Gothic Christianity/Ulfilas, which does not exist in the current plan (see Missing Visual Moments below).

---

## Character Accuracy Issues

### Marcus Aurelius
- **Cloak error (Image 5):** "Fur cloak" contradicts "rough Greek cloak of a philosopher." This is a defining character trait — the ascetic philosopher who rejected aristocratic comfort. Must be corrected.
- **Character table says "campaign cloak"** — also vague. Should say "rough Greek philosopher's cloak (tribon/pallium), campaign setting."

### Commodus
- **Hand specificity (Image 8):** The text is precise about left-hand/right-hand usage. Commodus held the severed ostrich head in his LEFT hand and the bloody sword in his RIGHT. He was a left-handed secutor. Image prompts should be explicit about this.
- **Hercules bust hands (Image 9):** Club in RIGHT hand, golden apples in LEFT. Should be specified.

### Diocletian
- **Origin description:** Character table says "freedman's son." Text says "the son of a scribe, or perhaps a freedman." The ambiguity should be preserved, or the character note should say "humble origins, son of a scribe or freedman."
- **Missing visual details:** "Shoes adorned with precious stones, robes of purple silk" and the jeweled diadem are mentioned in the character table but should be more prominent in image 14 (accession) and image 15.

### Constantine
- **Chi-rho vs. cross:** The visual plan correctly uses chi-rho. Maintain this — do NOT let image generation drift to a cross, which is Eusebius's later embellishment.
- **Low golden seat at Nicaea:** Correctly noted. The text says "reportedly set lower than the bishops' chairs." This physical arrangement is crucial.

### Fritigern
- **Missing key scene:** Fritigern's most dramatic moment — the banquet at Marcianople where he talks his way out of an assassination, walks out, and rallies his people for war — has NO dedicated image. He appears in images 21 and 22 but neither captures his defining scene.
- **Adrianople role:** At Adrianople, Fritigern was the strategist sending fake peace envoys to buy time, not a front-line warrior. Image 22 should reflect this.

### Alaric
- **Arian Christian identity underrepresented.** The text emphasizes Alaric's Christianity (ordering sanctuaries, Gothic soldiers escorting sacred vessels). The visual plan depicts him only as a military figure at the breach. His faith is a crucial character detail that distinguishes the 410 sack from simple barbarian destruction.

---

## Missing Visual Moments the Text Vividly Describes

These are passages with strong visual content that have no dedicated image:

### High Priority

1. **Marcus Aurelius's auction (Part II).** "He sold the imperial furniture at auction in the Forum of Trajan — gold and crystal goblets, murrhine cups, royal flagons, statues, paintings by great masters, even his wife Faustina's silken gold-embroidered robes and the jewels found in Hadrian's private cabinet. The sale lasted two months." — A powerfully visual scene with no image.

2. **Fritigern at Lupicinus's banquet (Part VII).** "Lupicinus invited the Gothic leaders to a banquet at Marcianople, the Roman commander — reclining at the prodigal table amid noisy entertainments, drowsy and half drunk — had their bodyguards killed. Fritigern... walked out of the dining hall, and immediately rallied his people for war." — The text's most vivid Fritigern scene is not depicted.

3. **Alaric's river burial (Part VIII).** "His warriors diverted the river Busento, buried their king in its bed with the spoils of Rome, then turned the waters back and killed every captive who had dug the grave, so that none might ever reveal where the conqueror of the Eternal City lay." — One of the text's most haunting images, completely absent from the visual plan.

4. **Gothic soldiers escorting sacred vessels to St. Peter's (Part VIII).** "Orosius records Gothic soldiers escorting sacred vessels back to Saint Peter's in solemn procession through streets still echoing with the chaos of plunder." — The juxtaposition of piety and destruction is the emotional core of the 410 sack narrative.

5. **Zenobia of Palmyra (Part IV).** "Multilingual, ferociously ambitious, claiming descent from Cleopatra herself — whose armies conquered Egypt, Arabia, and Anatolia until she controlled a third of the Roman world." She appears in the character table but has NO image. Aurelian parading her "in golden chains" through Rome is also absent.

### Medium Priority

6. **The Codex Argenteus / Ulfilas's Gothic Bible (Part VII).** "Written in silver and gold ink on purple-dyed vellum, one hundred and eighty-seven leaves preserved at the university library in Uppsala." — The text uses this as evidence of Gothic civilization. No image.

7. **Cassius Dio chewing laurel leaves (Part III).** "Who was there, who watched, who chewed laurel leaves from his garland and persuaded those sitting near him to do the same, so that the steady movement of their jaws might conceal the laughter that would have meant their deaths." — An extraordinarily vivid eyewitness detail with no visual representation.

8. **The Charlemagne coronation / Treaty of Rome (Part IX).** "On Christmas Day of the year 800, Pope Leo III crowned Charlemagne in Saint Peter's Basilica" and "in 1957, six nations gathered in the Palazzo dei Conservatori on the Capitoline Hill itself to sign the Treaty of Rome." — The story's thematic conclusion about Rome's persistence has no visual capstone.

9. **Commodus clubbing lashed-together amputees (Part III).** "Citizens who had lost their feet through injury or illness were lashed together so Commodus could club them to death, pretending they were giants or serpent-footed monsters." — Perhaps too disturbing to depict, but the text presents it as peak horror.

10. **The debasement of coinage close-up (Part IV).** The text gives extraordinary numismatic detail about the denarius declining from 95% silver to the antoninianus at 2.5%. A macro shot of progressively debased coins would be a powerful educational image.

---

## Quiz Image Mapping Recommendations

The quiz section in `config.json` uses `image` values that should correspond to the visual plan's 0-based indices. Current mappings checked against the text's `%% QUIZ: word=X image=Y` annotations:

| Word | Config `image` | Text `%% QUIZ image=` | Visual plan image | Match? | Recommendation |
|------|---------------|----------------------|-------------------|--------|----------------|
| apotheosis | 1 | 1 | `cold_open_melted_coins` | **Weak** | Image 1 is a close-up of melted coins, not Rome at its zenith. The word is used for Rome at its peak. **Recommend image 2** (`rome_panoramic_zenith`). |
| sempiternal | 2 | 2 | `rome_panoramic_zenith` | **OK** | Rome's panoramic splendor fits "enduring without end." Acceptable. |
| pellucid | 5 | 5 | `marcus_meditations_tent` | **Good** | Marcus writing — clear thinking. Good match. |
| flagitious | 8 | 8 | `commodus_arena` | **Good** | Arena depravity fits "shamefully wicked." |
| crapulence | 9 | 9 | `commodus_hercules_bust` | **OK** | The bust represents the overindulgence, though the word's context is about spectators' nausea. Image 8 (arena) might work better, but 9 is defensible. |
| skulduggery | 7 | 7 | `marcus_equestrian_moonlight` | **Poor** | Image 7 is Marcus's death/statue. Skulduggery refers to Commodus's court intrigue. **Recommend image 10** (`commodus_assassination`) — the court conspiracy to kill Commodus is literal skulduggery. |
| vicissitude | 10 | 10 | `commodus_assassination` | **Weak** | The word describes the Third Century Crisis, not the assassination. **Recommend image 12** (`crisis_collapse`) — the composite of chaos and upheaval. |
| ignominious | 11 | 11 | `valerian_before_shapur` | **Good** | Valerian's capture is the epitome of ignominy. |
| contumely | 14 | 14 | `diocletian_accession` | **Weak** | Image 14 is Diocletian's accession. Contumely refers to the persecution of Christians. **Recommend image 15** (`tetrarchs_persecution`) — the church burning is direct contumely. |
| sangfroid | 15 | 15 | `tetrarchs_persecution` | **Poor** | Image 15 is persecution/Tetrarchs. Sangfroid refers to Diocletian's cool retirement and cabbage quip. **Recommend image 16** (`split_palace_cabbages`). |
| metanoia | 17 | 17 | `milvian_bridge_battle` | **Good** | Constantine's conversion moment. |
| numinous | 18 | 18 | `council_of_nicaea` | **OK** | Numinous in the text refers to Constantinople, not Nicaea. **Recommend image 19** (`constantinople_founding`). |
| puissant | 21 | 21 | `danube_crossing_refugees` | **Weak** | Image 21 is pathetic refugees, not martial power. The word describes the "old martial confidence" that was shattered. **Recommend image 22** (`adrianople_rout`) — the moment puissant confidence is destroyed — or image 20 (`huns_steppe`) showing the power that overthrew it. |
| fuliginous | 22 | 22 | `adrianople_rout` | **Weak** | Fuliginous refers to smoke over burning Rome in 410, not Adrianople. **Recommend image 23** (`porta_salaria_breach`) or **image 24** (`forum_fire_melted_coins`) — both show the fire and smoke the word describes. |
| hiraeth | 23 | 23 | `porta_salaria_breach` | **OK** | The sack triggers the longing. Acceptable, though the word is about Jerome's response, not the breach itself. |
| malneirophrenia | 24 | 24 | `forum_fire_melted_coins` | **OK** | The burning Forum as a nightmare made real. Good match. |
| crepuscule | 24 | 24 | `forum_fire_melted_coins` | **OK** | Crepuscule (twilight) — the dimming world. Shares image with malneirophrenia. Consider whether two words sharing one image is a problem for the quiz cards. |
| palimpsest | 26 | 26 | `romulus_augustulus_abdication` | **Weak** | Image 26 is the boy emperor abdicating. Palimpsest refers to layered civilizations in the East. **Recommend image 29** (`palimpsest_closing`) — the actual palimpsest image. |

### Summary of Recommended Quiz Image Changes

| Word | Current | Recommended | Reason |
|------|---------|-------------|--------|
| apotheosis | 1 | **2** | Zenith of Rome, not melted coins |
| skulduggery | 7 | **10** | Court conspiracy, not Marcus's death |
| vicissitude | 10 | **12** | Third Century crisis composite |
| contumely | 14 | **15** | Christian persecution scene |
| sangfroid | 15 | **16** | Diocletian's calm retirement |
| numinous | 18 | **19** | Constantinople, not Nicaea |
| puissant | 21 | **22** | Martial power shattered at Adrianople |
| fuliginous | 22 | **23** or **24** | Smoke and fire over Rome, not Adrianople |
| palimpsest | 26 | **29** | The actual palimpsest image |

---

## Overall Fidelity Score

**72/100 — Good foundation with significant fixable issues.**

The visual plan demonstrates a strong reading of the source text and excellent structural coverage of the nine-part narrative. The 30-image breakdown covers the major beats, and the reference image system is well thought out. However, there are several categories of concern:

### Top Priorities (must fix)

1. **Marcus's cloak (Image 5).** "Fur cloak" must become "rough Greek philosopher's cloak." This is a character-defining detail and contradicts the text directly.

2. **Quiz image mappings.** Nine of eighteen mappings are weak or poor. The quiz cards will pair vocabulary words with images that don't illustrate their context. This is a pedagogical problem — students see "skulduggery" paired with Marcus Aurelius's death, or "fuliginous" with the Battle of Adrianople. The recommended remapping above should be applied.

3. **Image 29 reference mismatch.** The Codex Argenteus is NOT a palimpsest. The closing image needs a different reference (an actual palimpsest manuscript).

4. **Image 8 hand specificity.** Commodus's left-handedness and the specific hand arrangement (severed head in LEFT, sword in RIGHT) must be explicit in the prompt.

### High Priority (should fix)

5. **Alaric's Christian restraint is absent.** The 410 sack images show only destruction. The text's emphasis on sanctuaries, sacred vessel processions, and Arian Christian identity is a major thematic point — Rome's conqueror was more Christian than barbarous.

6. **Fritigern's banquet scene is missing.** His most dramatic moment (Lupicinus's trap, the walk-out, the pivot to war) has no image despite being one of the most vivid scenes in the text.

7. **Alaric's river burial is missing.** One of the story's most haunting passages — diverting the Busento, burying the king with Rome's spoils, killing the gravediggers — deserves visual representation.

8. **Image 11 (Naqsh-e Rostam) should show Achaemenid tombs above.** The "dynastic appropriation" — Sassanid relief carved beneath Achaemenid royal tombs — is the entire point of the location.

### Medium Priority (nice to fix)

9. **Image 7 needs a decision: deathbed or statue.** The "or" should be resolved.
10. **Image 15 should show Tetrarchs embedded in building, not freestanding.**
11. **Huns should be depicted as beardless (Image 20).**
12. **Zenobia has no image despite being in the character table.**
13. **Image 3 Pantheon prompt should clarify light beam vs. literal rain.**
14. **Image 2 should explicitly include velarium and Trajan's Column.**
