# YouTube Upload Metadata

## Title

The Salon on the Rue Saint-Honore | Rare Vocabulary in Context — An AI-Narrated Story of Enlightenment Paris (1753–1794)


## Description

An hour-long immersive audiobook that teaches rare and sophisticated English vocabulary through vivid historical fiction. The story follows Marguerite Tessier, a provincial widow, as she enters the intellectual world of 18th-century Parisian salons and witnesses four decades of Enlightenment and Revolution — from Madame Geoffrin's legendary Wednesday gatherings in 1753 to the Terror in 1794.

Hundreds of uncommon English words — acedia, caliginous, coruscating, facund, limerence, pauciloquent, rebarbative, selcouth, susurrant, vespertine, and many more — are woven into the prose so that their meaning becomes clear from narrative context alone. No definitions, no flashcards: just a compelling story that makes listening itself a natural act of vocabulary acquisition.

Every element of this video — the writing, narration, 30 period illustrations, 8 animated sequences, thumbnail, and final video assembly — was produced through AI-assisted tooling, directed and curated by a human. This description documents the full production pipeline in detail.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PRODUCTION PIPELINE — AI TOOLS & SERVICES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

◆ WRITING & ORCHESTRATION

Tool: Claude Code (CLI) by Anthropic
Model: Claude Opus 4.6 (claude-opus-4-6)

Claude Code served as the creative partner and production orchestrator for the entire project. In conversational collaboration with a human director, it:
- Wrote the original 12,000-word story, embedding rare English vocabulary in natural narrative context
- Researched 25 historical reference paintings and compiled a visual reference guide with museum locations, artist attributions, and Wikimedia Commons sources
- Wrote all Python production scripts (narration, image generation, animation, thumbnail, video assembly)
- Engineered detailed image generation prompts, one per scene, with character and setting descriptions informed by the reference paintings
- Reviewed all 30 generated illustrations and identified 4 for re-generation with improved prompts
- Designed a tiered animation priority system (critical / high-impact / atmospheric) and wrote motion descriptions for each animated scene
- Planned the video assembly timeline: chapter-aligned image timing, Ken Burns preset cycling, animation insertion timing and crossfade blending
- Wrote all metadata, annotations, and this description

All scripts were executed via `uv run` with PEP 723 inline script dependencies.


◆ NARRATION — ElevenLabs Text-to-Speech

Service: ElevenLabs (elevenlabs.io)
Model: eleven_multilingual_v2
Voice ID: lfBVYbXnblkOddWFfEIg
Output format: MP3, 44100 Hz, 128 kbps
Final duration: 60 minutes 26 seconds (3625.6s)

The narration was generated in overlapping chunks of up to 4,500 characters each, with 500 characters of surrounding text passed as prosody context (previous_text / next_text) to maintain natural intonation across chunk boundaries. SSML-style <break> tags were used for dramatic pauses between chapters (up to 3.0 seconds) and within dialogue beats (0.8–1.0 seconds).

Voice parameters were tuned per chapter to match the narrative mood. The ElevenLabs API exposes four key controls:
- stability (0.0–1.0): lower values allow wider emotional range; higher values produce steadier delivery
- similarity_boost (0.0–1.0): fidelity to the original voice sample
- style (0.0–1.0): amplifies the voice's natural expressive characteristics
- speed (0.7–1.2): playback rate

Per-section voice settings used in this production:

  Title — stability=0.65, style=0.10, speed=0.82
    Slow, authoritative, measured. Sets the tone.

  Part I (A Letter of Introduction) — stability=0.45, style=0.35, speed=0.92
    Sensory, descriptive, warm. Marguerite arrives in Paris.

  Part II (The Great Work) — stability=0.50, style=0.30, speed=0.93
    Intellectual energy, admiration. The Encyclopedie in full production.

  Part III (The Rupture) — stability=0.28, similarity_boost=0.80, style=0.50, speed=0.90
    Emotional, mournful. Diderot and Rousseau's friendship shatters.

  Part IV (Cafe de l'Europe) — stability=0.40, style=0.40, speed=0.94
    Lively, convivial, daring. D'Holbach's radical dinner table.

  Part V (Words as Weapons) — stability=0.50, style=0.28, speed=0.92
    Analytical, sharp. Voltaire, art criticism, the opera war.

  Part VI (Kingdom of the Blind) — stability=0.25, similarity_boost=0.80, style=0.55, speed=0.88
    Intimate, tragic, tender. Julie de Lespinasse's life and death.

  Part VII (Old World Meets the New) — stability=0.45, style=0.35, speed=0.88
    Grandeur, historical weight, elegiac. Franklin, Voltaire's death.

  Part VIII (The Gathering Storm) — stability=0.35, similarity_boost=0.80, style=0.45, speed=0.96
    Darkening, urgent, ominous. Bread crisis, frozen Seine.

  Part IX (Fall of the Bastille) — stability=0.20, similarity_boost=0.80, style=0.60, speed=0.98
    Dramatic, fast-paced, visceral. Revolution breaks.

  Part X (What Endured) — stability=0.60, style=0.15, speed=0.85
    Reflective, measured, final. Epilogue.

Chunks were concatenated into the final M4B audiobook using ffmpeg, with chapter markers embedded for navigation.


◆ ILLUSTRATIONS — Google Gemini (30 images)

Service: Google AI Studio / Gemini API (ai.google.dev)
Model: gemini-3-pro-image-preview (also known as "Nano Banana Pro")
SDK: google-genai (Python)
Output: 1376 x 768 pixels, 16:9, PNG
Image count: 30

Each image was generated by sending the Gemini model a composed prompt consisting of:
1. A universal style prefix (applied to all 30 images)
2. A scene-specific description (characters, setting, composition, mood)
3. Two style anchor paintings (included as image inputs in every call for visual consistency)
4. Up to 4 additional reference paintings as character/setting anchors (varied per scene)

The universal style prefix:
"Museum-quality painting of 18th-century France with vivid narrative storytelling. Rendered in the luminist style of Albert Bierstadt's Mount Corcoran: dramatic golden light breaking through atmosphere, luminous haze, breathtaking depth, smooth radiant gradients from brilliant highlights to rich shadow. Warm palette of amber, gold, honey, deep umber, and soft blue-grey. Interior scenes glow with candlelight and firelight diffused through hazy air — light itself is a character. Exterior scenes have epic atmospheric perspective with golden-hour luminosity. Period-authentic 1750s–1790s French costume and architecture in exquisite detail. Every face tells a story — expressive, psychologically rich, full of life. Clean edges between subjects with clear foreground/background depth separation. 16:9 cinematic widescreen composition. No canvas texture, no craquelure, no grain — clean high-resolution luminous render."

The two style anchor paintings, included in every API call:
- Anicet Charles Gabriel Lemonnier, "In the Salon of Madame Geoffrin in 1755" (1812) — warm candlelit salon interior, period furniture, group composition
- Joseph Wright of Derby, "An Experiment on a Bird in the Air Pump" (1768) — dramatic chiaroscuro, candlelight, painterly depth

The style was designed to be animation-compatible: no canvas texture, no craquelure, no film grain — clean smooth surfaces that would not produce artifacts when processed by Veo 3's image-to-video generation.

After initial batch generation, 4 images were reviewed and re-generated with improved prompts:
- #13 (Salon at the Louvre): Diderot made more prominent as the focal point in the foreground
- #18 (Franklin in Paris): Franklin's baldness and plain dress made more visually distinct from the powdered aristocrats
- #22 (Bread crisis): English "BAKERY" sign corrected to French "BOULANGERIE"
- #29 (Ideas endured): Generic modern scene replaced with a university library showing the Encyclopedie and the Declaration des droits de l'homme

Originals were preserved as backups in visuals/originals/ before re-generation.


◆ ANIMATIONS — Google Veo 3 (8 scenes)

Service: Google AI Studio / Veo API (ai.google.dev)
Model: veo-3.0-generate-001
SDK: google-genai (Python)
Clip duration: 8 seconds each
Aspect ratio: 16:9
Person generation: allow_adult
Delivery: Async operation polling (15-second intervals, 10-minute timeout)

10 animations were generated from still images using image-to-video generation, with detailed per-scene motion prompts. 2 were excluded from the final video (Pont Neuf arrival and Bastille storming) because the motion looked unnatural. The remaining 8 animations are used:

Tier 1 — Structural (opening / climax / ending):
  #0 Title card (loopable) — Slow push-in toward the fireplace. Firelight flickers, casting dancing shadows. Chandelier candles glow. Dust motes drift through golden light. Still and expectant.
  #28 Empty salon ending (loopable) — Extremely slow push-in. Dust motes in pale light. Single candle gutters and threatens to go out. The room is haunted by absence.

Tier 2 — Key emotional beats:
  #4 Diderot holding forth — Diderot gestures expressively. Golden light rays shift. Listeners react — a head tilts, someone leans forward.
  #17 Julie's deathbed (loopable) — Almost completely still. Single candle flame flickers. Shadows shift slowly across faces. The woman is motionless. Only the candle lives.
  #20 Voltaire's funeral — Funeral procession moves slowly right to left. Torch flames flicker, smoke drifting upward. Sky deepens from purple to dark blue.
  #26 Marguerite at window (loopable) — Slow push-in toward window. Outside, smoke rises and drifts. Light shifts as smoke passes. Contemplative.

Tier 3 — Atmospheric immersion:
  #22 Bread crisis (loopable) — Queue shuffles forward slowly. Breath mist rises. Soldier adjusts grip. Tension in every small movement.
  #23 Frozen Seine (loopable) — Bank fires flicker, sparks rise. Smoke drifts across ice. People shift and warm their hands. Grey clouds behind Notre-Dame.

Each motion prompt was designed for the specific scene — describing only the desired motion, not the scene content (the source image already provides that). Loopable animations bookend in similar states for seamless repetition.


◆ VIDEO ASSEMBLY — ffmpeg

Tool: ffmpeg (ffmpeg.org)
Encoding: H.264 (libx264), CRF 18, "fast" preset
Resolution: 1280 x 720 (720p), 24 fps
Pixel format: yuv420p
Final output: 473 MB, 60 minutes 26 seconds

The video was assembled from 30 segments, one per illustration, with timing derived from the audiobook's embedded chapter markers. Each chapter's duration was divided equally among its assigned images.

Visual treatment:
- All 30 images receive Ken Burns pan/zoom treatment using ffmpeg's zoompan filter (source images upscaled to 2560px wide, then cropped/panned at 1280x720). Four presets cycle for variety: zoom_in, pan_right, zoom_out, pan_left.
- The 8 animated scenes use the "painting comes alive" technique: the still image with Ken Burns plays, then crossfades (1.5-second xfade transitions) into the 8-second animation clip, then crossfades back to the still. Loopable animations are inserted 2–3 times across their segment; non-loopable animations appear once.
- Segments were joined via ffmpeg's concat demuxer (lossless concatenation).
- The full narration audio was muxed in, with chapter markers preserved from the original M4B for YouTube chapter support.

Ken Burns zoompan parameters:
- zoom_in: z starts at 1.0, ends at 1.12, centered
- zoom_out: z starts at 1.12, ends at 1.0, centered
- pan_right: z fixed at 1.15, x pans left to right
- pan_left: z fixed at 1.15, x pans right to left


◆ THUMBNAIL

Service: Google Gemini API
Model: gemini-3-pro-image-preview
Output: 1376 x 768 pixels, PNG

Diderot commanding the salon — a large man in a rumpled blue-grey robe, arm raised in passionate mid-gesture, surrounded by rapt listeners in silk and powdered wigs. Crystal chandelier, luminous golden atmospheric haze in the style of Bierstadt's Mount Corcoran. The composition is bold and centered for readability at thumbnail size. Generated with the same style anchors and Diderot portrait reference used for the story illustrations.


━━━━━━━━━━━━━━━━━━━━━━━━
CHAPTERS
━━━━━━━━━━━━━━━━━━━━━━━━

00:00 Title
00:05 Part I — A Letter of Introduction
07:10 Part II — The Great Work
13:46 Part III — The Rupture
19:21 Part IV — The Cafe de l'Europe
24:26 Part V — Words as Weapons
30:52 Part VI — Kingdom of the Blind
37:21 Part VII — Old World Meets the New
43:21 Part VIII — The Gathering Storm
49:02 Part IX — Fall of the Bastille
55:09 Part X — What Endured


━━━━━━━━━━━━━━━━━━━━━━━━
SCENE-BY-SCENE ANNOTATIONS
━━━━━━━━━━━━━━━━━━━━━━━━

Each timestamp corresponds to an AI-generated illustration. Scenes marked with [ANIMATED] include Veo 3 animation clips blended into the Ken Burns still.

00:00 — TITLE CARD [ANIMATED]
  Empty 18th-century salon: gilded fauteuils in a circle around a marble fireplace, crystal chandelier, Boucher painting on panelled walls, golden candlelight. Space for title text overlay. No people present.
  Animation: Firelight flickers warmly, casting dancing shadows on walls and ceiling. Dust motes drift through golden light. The room breathes with living firelight — still and expectant.
  References: Lemonnier salon painting, Wright of Derby

00:05 — MARGUERITE ARRIVES IN PARIS
  A young woman in modest provincial clothing crosses the Pont Neuf on a blustery March day. The Paris skyline stretches behind her — spires, rooftops, the Seine below. She clutches a letter of introduction. Grey overcast sky with hints of breaking light.
  References: Raguenet, "A View of Paris from the Pont Neuf"

02:27 — PARIS STREET CHAOS
  A bustling street along the Seine: criers hawking wares, coachmen in narrow lanes, flower sellers with baskets, ragged urchins darting between legs, porters carrying loads, bouquinistes at their stalls. Vivid street life, crowded composition, earthy tones.
  References: Raguenet, "A View of Paris from the Pont Neuf"

04:48 — GEOFFRIN'S SALON
  Interior of Madame Geoffrin's salon: a stout older woman in dove-grey silk warmly greets a younger woman at the doorway. Candlelit room behind them — fauteuils, marble fireplace, paintings on panelled walls, crystal chandelier.
  References: Lemonnier salon painting; Loir, "Portrait of Madame Geoffrin"

07:10 — DIDEROT HOLDING FORTH [ANIMATED]
  Diderot in his blue-grey robe gestures passionately with both hands. Rapt listeners sit around him in fauteuils — leaning forward, some with knowing smiles. Candlelight catches his expressive face. Books and papers scattered nearby.
  Animation: Diderot's hands move with rhetorical emphasis. Golden light rays shift as dust motes drift. Listeners react — a head tilts, someone leans forward.
  References: Van Loo, "Portrait of Diderot" (1767); Lemonnier salon painting

09:22 — D'ALEMBERT AT HIS DESK
  D'Alembert alone in his modest study: a slight, wry man at a cluttered desk with quill in hand. Terrestrial globe, mathematical papers covered in equations, inkwell. Single candle illuminates his face. Spare, unadorned room.
  References: La Tour, "Portrait of d'Alembert" (1753)

11:34 — ENCYCLOPEDIE FOLIO
  Close view of an open Encyclopedie folio on a reading stand: beautifully engraved plates showing technical diagrams of machinery and crafts. Warm candlelight on the pages. Quill and inkwell beside the volume. Leather binding and gilt edges catch the light.
  References: Encyclopedie frontispiece (BnF)

13:46 — JULIE AND MARGUERITE
  Two women on a settee by the fireplace in intimate conversation. The younger (Julie) confides earnestly, leaning forward; the other (Marguerite) listens with deep concern. Firelight flickers across their faces. Close, warm composition.
  References: Carmontelle, "Portrait of Julie de Lespinasse"

15:38 — ROUSSEAU THE OUTSIDER
  Rousseau standing apart from a salon gathering: a brooding man in an Armenian caftan and fur cap, positioned at the room's edge. Elegantly dressed guests converse in groups behind him. His expression is wary and intense. Dramatic side-lighting.
  References: Ramsay, "Portrait of Rousseau in Armenian Dress" (1766); Lemonnier salon painting

17:30 — THE RUPTURE
  Two men turning away from each other in the center of a salon. One (Rousseau) passionate and agitated in Armenian dress; the other (Diderot) controlled but pained in blue-grey robe. Guests watch in uncomfortable silence from the periphery. The space between them is charged and empty.
  References: Ramsay, "Portrait of Rousseau"; Van Loo, "Portrait of Diderot"

19:21 — GRAND DINNER AT D'HOLBACH'S
  A long table seating a dozen guests: lavish food, wine bottles, silver candelabra. Animated philosophical debate — men gesturing, laughing, arguing. One woman visible among the men. Rich warm light from multiple candelabra.
  References: Carmontelle, "Portrait of d'Holbach" (1766); Lemonnier salon painting

21:54 — HUME AND THE ATHEISTS
  David Hume with startled surprise at the dinner table as d'Holbach counts on his fingers, explaining something provocative. Other diners laughing heartily. Wine glasses raised. Hume's round face registers genuine amazement.
  References: Carmontelle, "Portrait of d'Holbach"

24:26 — VOLTAIRE AT FERNEY
  A skeletal old man with piercing, mischievous eyes writes furiously with a quill at his desk. Dressing gown and nightcap. Swiss mountains visible through the window behind him. Papers, books, and pamphlets piled around him. Sardonic half-smile. Sharp, hawk-like features.
  References: Houdon, "Bust of Voltaire" (1778); Largilliere, "Portrait of Voltaire" (c. 1724)

26:34 — THE SALON EXHIBITION AT THE LOUVRE
  Paintings hung floor to ceiling on crowded gallery walls. In the foreground center, a large man in a blue-grey robe (Diderot) stands with his back partly to us, scribbling notes while studying a canvas. He is the clear focal point — larger and closer than other well-dressed visitors behind him.
  References: Van Loo, "Portrait of Diderot"

28:43 — THE OPERA WAR
  Two factions of Parisian society arguing passionately in an opera theater box: powdered wigs askew, fans waving, fingers pointing, faces flushed. The stage is blurred behind them. Red velvet, gold ornament, candlelit theater. Comic intensity — a battle of taste.
  References: Lemonnier salon painting

30:52 — BLIND MADAME DU DEFFAND
  An elderly woman gripping the armrests of her chair in a darkened chamber. Her sightless face turns toward a sound — sharp intelligence mixed with betrayal and bitterness. The room is almost completely dark, lit only by a distant single candle. Claustrophobic intimacy.
  References: Carmontelle, "Presumed Portrait of Madame du Deffand" (c. 1760)

33:01 — JULIE DE LESPINASSE'S NEW SALON
  A modest but warm room with simple furnishings. An animated young woman (Julie) draws out a shy, serious young man (Condorcet), her hand gesturing encouragingly. Other guests arranged informally — some on cushions, some standing. Warm firelight.
  References: Carmontelle, "Portrait of Julie de Lespinasse"; Greuze, "Portrait of Condorcet"

35:11 — JULIE'S DEATHBED [ANIMATED]
  A wasting young woman lies in a narrow bed, face pale and drawn. D'Alembert sits at the bedside, holding her hand, face creased with grief. A single candle casts deep shadows. Dim, spare room. Rembrandt-like intimacy.
  Animation: Almost completely still. The single candle flame flickers gently, making shadows shift slowly across walls and faces. The man at the bedside breathes — the faintest rise and fall of shoulders. The woman is motionless. Only the candle lives.
  References: La Tour, "Portrait of d'Alembert"; Carmontelle, "Portrait of Julie de Lespinasse"

37:21 — FRANKLIN IN PARIS
  A stout older man, completely bald on top with long grey hair at the sides, wearing small round spectacles, a plain dark-brown wool coat, and a simple fur cap. No wig, no powder, no lace. He stands calmly surrounded by French aristocrats in elaborate powdered wigs, embroidered silk, and lace cravats. The visual contrast is extreme.
  References: Duplessis, "Portrait of Benjamin Franklin" (1778)

39:21 — FRANKLIN AND VOLTAIRE EMBRACE
  Two old men — one stout and plain (Franklin), one skeletal and sharp (Voltaire) — clasping each other while a crowd of academicians watches with emotion. Light streams through tall windows. A historic, iconic moment.
  References: Duplessis, "Portrait of Franklin"; Houdon, "Bust of Voltaire"

41:21 — VOLTAIRE'S FUNERAL [ANIMATED]
  A solemn funeral cortege through Paris at twilight: torches and a draped carriage moving through narrow streets. Crowds line the route and watch from windows. Purple-grey twilight sky above rooftops.
  Animation: The procession moves slowly right to left. Torch flames flicker and gutter, smoke drifting upward. Onlookers shift and bow their heads. The sky deepens from purple to dark blue.
  References: Largilliere, "Portrait of Voltaire"; Raguenet, "Pont Neuf"

43:21 — HAMEAU DE LA REINE
  The Hameau de la Reine at Versailles: thatched-roof cottages with absurdly manicured gardens. Marie Antoinette in a simple white muslin dress playing at pastoral life. Picturesque but artificial — luxury pretending to be rustic.
  References: Photograph, Hameau de la Reine; Vigee Le Brun, "Marie-Antoinette a la Rose"

45:15 — BREAD CRISIS [ANIMATED]
  A long queue of gaunt, ragged people waiting outside a Parisian boulangerie in winter. Hollow cheeks, threadbare clothing, desperate eyes. Armed soldiers stand guard. Dark overcast sky. Nearly empty shelves. Frost on cobblestones.
  Animation: The queue shuffles forward slowly. Breath mist rises from gaunt figures. A soldier adjusts his grip. Wind catches threadbare clothing. Tension in every small movement.
  References: Raguenet, "Pont Neuf"

47:09 — THE FROZEN SEINE [ANIMATED]
  The frozen Seine, winter 1788–89: people on thick ice, fires burning on riverbanks. Notre-Dame looms through grey mist. Bleak and extraordinary — the river itself has stopped. Cold blue-grey tones with orange firelight.
  Animation: Bank fires flicker and crackle, sparks rising. Smoke drifts across ice. People shift their weight and warm their hands. Breath mist rises. Grey clouds drift behind Notre-Dame.
  References: Raguenet, "Pont Neuf"

49:02 — THE TENNIS COURT OATH
  Deputies packed into a bare indoor tennis court, arms raised in solemn oath. Wind blows through open windows, billowing curtains. One man stands on a table leading the oath. Raw, improvised dignity in a plain space.
  References: David, "The Tennis Court Oath" (sketch)

51:05 — STORMING OF THE BASTILLE
  Smoke and cannon fire. A surging crowd with pikes, muskets, and improvised weapons presses toward the medieval fortress. The drawbridge is down. Chaos, smoke, determination. The fortress towers loom above.
  References: Houel, "Prise de la Bastille" (1789); Lallemand, "The Storming of the Bastille"

53:07 — MARGUERITE AT THE WINDOW [ANIMATED]
  An elderly woman silhouetted at a tall window, looking out over eastern Paris. Smoke rises from the direction of the Bastille. Her posture is still, contemplative — she has seen the world she knew being unmade.
  Animation: Slow push-in toward the window. Distant smoke drifts across the sky. Light shifts as smoke passes — rays appear and fade. Curtain edges sway faintly.
  References: Houel, "Prise de la Bastille"

55:09 — THE TERROR
  A tumbril rolls through a Paris street during the Terror. Sans-culottes in red phrygian caps and tricolor cockades line the route. Grim faces. Revolutionary banners and pikes. Overcast sky.
  References: Boilly, "Les 35 tetes d'expression"

56:54 — EMPTY SALON [ANIMATED]
  The same salon from the title card, now abandoned. Dust covers the fauteuils, cobwebs on the chandelier, paintings askew. A single guttering candle about to go out. Pale light through shuttered windows. Dust motes in the air.
  Animation: Extremely slow push-in. Dust motes drift through pale shafts of light. The candle flame gutters and leans, threatening to go out — it recovers. Light shifts through shutters as if clouds pass. The room is haunted by absence.
  References: Lemonnier salon painting; Wright of Derby

58:39 — IDEAS ENDURED
  A modern university library bathed in warm golden sunlight. On a prominent table, an old leather-bound Encyclopedie lies open beside modern books and a laptop. A framed Declaration des droits de l'homme hangs on the wall. Students study in the background. The warm Bierstadt-like golden light connects past to present.
  (No period style anchors — contemporary setting, luminous, hopeful.)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
HISTORICAL FIGURES IN THE STORY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Madame Geoffrin (Marie Therese Rodet Geoffrin, 1699–1777) — The most prominent salonniere of the French Enlightenment. Her salon at 374 Rue Saint-Honore hosted Mondays for artists and Wednesdays for writers. Known for her tact, discretion, and ruthless hospitality.

Denis Diderot (1713–1784) — Editor-in-chief of the Encyclopedie. A large, animated man in a blue-grey robe, he was one of the great talkers of the age. His conversation ranged torrentially across philosophy, science, art, and morality.

Jean le Rond d'Alembert (1717–1783) — Mathematician and co-editor of the Encyclopedie. A foundling abandoned on the steps of a church. His Preliminary Discourse mapped the entire tree of human knowledge. Devoted to Julie de Lespinasse.

Jean-Jacques Rousseau (1712–1778) — Philosopher and contrarian. His Discourse on Inequality argued that civilization corrupted natural goodness. Wore an Armenian caftan. His rupture with Diderot fractured the philosophe movement.

Baron d'Holbach (Paul-Henri Thiry, 1723–1789) — Wealthy German-born philosopher. His salon on the Rue Royale, called "the Cafe de l'Europe," hosted the most radical atheist discussions in Paris. His dinners featured excellent wine and perfect candor.

Julie de Lespinasse (1732–1776) — Salonniere and companion to Madame du Deffand. Illegitimate daughter of the Comtesse d'Albon. Her own salon drew the finest minds. Her letters to the Comte de Guibert are among the great love letters in French literature. Died at 43.

Madame du Deffand (Marie de Vichy-Chamrond, 1697–1780) — Blind salonniere. Completely blind by 1753, she held court at the Convent of Saint-Joseph, retaining "all her vivacity, wit, memory, judgement, passions and agreeableness." Horace Walpole was her great correspondent.

Voltaire (Francois-Marie Arouet, 1694–1778) — Philosopher, writer, and the most famous smile in 18th-century Europe. Exiled to Ferney for decades, he returned to Paris in 1778 to a hero's welcome and died weeks later.

Benjamin Franklin (1706–1790) — American diplomat in Paris from 1776 to 1785. His plain brown coat, fur cap, and spectacles amid the powdered aristocrats of Versailles became a symbol of republican simplicity. The most recognizable face in France during his years there.

Marquis de Condorcet (1743–1794) — Mathematician and philosopher. Shy and reserved, he was drawn out by Julie de Lespinasse's encouragement. His ideas on voting theory, public education, and equal rights for women were centuries ahead of their time. Died during the Terror.

David Hume (1711–1776) — Scottish philosopher. Adored in Paris as "le bon David." Startled to learn that 15 of the 18 guests at d'Holbach's dinner table were atheists.

Jean-Francois Marmontel (1723–1799) — Writer and perpetual secretary of the Academie Francaise. Garrulous, amiable, without malice. His Memoires d'un pere provides invaluable firsthand accounts of salon life.

Marie Antoinette (1755–1793) — Queen of France. Her Hameau de la Reine — thatched cottages and ornamental farms at Versailles — epitomized the disconnect between court luxury and popular suffering.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
REFERENCE PAINTINGS USED IN PRODUCTION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

25 historical artworks were downloaded from Wikimedia Commons (public domain) and used as visual reference anchors during AI image generation. Each painting was resized to 1024px and passed to the Gemini model alongside the scene prompt so that the AI could match the character's appearance, period costume, setting, and atmosphere.

PORTRAITS:
  01 — Marianne Loir, "Presumed Portrait of Madame Geoffrin" (mid-18th c.)
       National Museum of Women in the Arts, Washington, D.C.
  02 — Louis-Michel van Loo, "Portrait of Denis Diderot" (1767)
       Musee du Louvre, Paris. Oil on canvas, 81 x 65 cm.
  03 — Maurice Quentin de La Tour, "Portrait of d'Alembert" (1753)
       Musee du Louvre, Paris. Pastel on paper.
  04 — Maurice Quentin de La Tour, "Portrait of Jean-Jacques Rousseau" (1753)
       Musee d'Art et d'Histoire, Geneva. Pastel on paper, 46.5 x 38 cm.
  05 — Allan Ramsay, "Portrait of Jean-Jacques Rousseau" (1766)
       National Galleries of Scotland, Edinburgh. Oil on canvas.
       Shows Rousseau in his Armenian dress — fur-trimmed cap and dark caftan.
  06 — Louis Carrogis Carmontelle, "Presumed Portrait of Madame du Deffand" (c. 1760)
       Musee Departemental des Vosges, Epinal. Pencil and watercolor.
  07 — Jean-Antoine Houdon, "Bust of Voltaire" (1778)
       Multiple collections: Louvre, NGA Washington, V&A London, Met New York.
  08 — Joseph Siffred Duplessis, "Portrait of Benjamin Franklin" (1778)
       Metropolitan Museum of Art, New York. Oil on canvas, 72.4 x 58.4 cm.
       The portrait used on the US $100 bill since 1914.
  09 — Attributed to Jean-Baptiste Greuze, "Portrait of Condorcet" (18th c.)
       Chateau de Versailles. Oil on canvas, 0.72 x 0.60 m.
  19 — Nicolas de Largilliere, "Portrait of Voltaire" (c. 1724–25)
       Musee Carnavalet, Paris. Shows the young Voltaire before his famous gauntness.
  20 — Francois-Hubert Drouais, "Portrait of Buffon" (1761)
       Musee Buffon, Montbard.
  21 — Louis-Michel van Loo, "Portrait of Helvetius" (c. 1755–59)
       National Trust Collections, UK.
  22 — Alexander Roslin, "Portrait of Marmontel" (1767)
       Musee du Louvre, Paris.
  23 — Louis Carmontelle, "Portrait of d'Holbach and Wife" (1766)
       Musee Conde, Chantilly. Watercolor on paper.
  24 — Carmontelle, "Portrait of Julie de Lespinasse" (c. 1760s)
       Drawing/watercolor.

HISTORICAL SCENES:
  10 — Anicet Charles Gabriel Lemonnier, "In the Salon of Madame Geoffrin in 1755" (1812)
       Musee National du Chateau de Malmaison. Oil on canvas, 196 x 261 cm.
       Painted for Empress Josephine. An idealized composite of the Enlightenment salon.
  11 — Jean-Pierre Houel, "Prise de la Bastille" (1789)
       Bibliotheque nationale de France. Watercolor, 37.8 x 50.5 cm.
  15 — Jean-Baptiste Lallemand, "The Storming of the Bastille" (c. 1789–91)
       Musee Carnavalet, Paris.
  26 — Jacques-Louis David, "The Tennis Court Oath" (sketch/study)
       Musee Carnavalet, Paris.

SETTINGS & ATMOSPHERE:
  12 — Nicolas-Jean-Baptiste Raguenet, "A View of Paris from the Pont Neuf"
       Getty Museum, Los Angeles.
  13 — Michel Barthelemy Ollivier, "Le The a l'anglaise" (1764)
       Chateau de Versailles.
  14 — Encyclopedie frontispiece
       Bibliotheque nationale de France.
  16 — Louis-Leopold Boilly, "Les 35 tetes d'expression"
       Musee Cognacq-Jay, Paris.
  17 — Louise Elisabeth Vigee Le Brun, "Marie-Antoinette a la Rose"
       Chateau de Versailles.
  18 — Joseph Wright of Derby, "An Experiment on a Bird in the Air Pump" (1768)
       National Gallery, London. The primary chiaroscuro style anchor.
  25 — Hameau de la Reine, Maison de la Reine
       Photograph, Wikimedia Commons.


━━━━━━━━━━━━━━━━━━━━━━━━
FURTHER READING
━━━━━━━━━━━━━━━━━━━━━━━━

PRIMARY SOURCES & MEMOIRS:
- Diderot & d'Alembert (eds.), "Encyclopedie, ou dictionnaire raisonne des sciences, des arts et des metiers" (1751–1772) — the 28-volume work at the center of the story
- Jean-Francois Marmontel, "Memoires d'un pere" — firsthand accounts of salon life and the philosophes
- Julie de Lespinasse, "Letters" — among the great love letters in French literature
- Denis Diderot, "Salons" (1759–1781) — pioneering art criticism written for Grimm's newsletter
- Jean-Jacques Rousseau, "Confessions" — his account of the rupture with Diderot
- Jean-Jacques Rousseau, "Discourse on the Origin of Inequality" (1755)
- Voltaire, correspondence — Theodore Besterman's edition
- David Hume, letters from Paris — accounts of the salon world from a Scottish perspective

SECONDARY WORKS:
- Dena Goodman, "The Republic of Letters: A Cultural History of the French Enlightenment" (Cornell, 1994)
- Robert Darnton, "The Business of Enlightenment: A Publishing History of the Encyclopedie" (Harvard, 1979)
- Benedetta Craveri, "The Age of Conversation" (New York Review Books, 2005) — the definitive history of salon culture
- Jonathan Israel, "Radical Enlightenment: Philosophy and the Making of Modernity" (Oxford, 2001)
- Philipp Blom, "Encyclopedie: The Triumph of Reason in an Unreasonable Age" (Fourth Estate, 2004)
- Stacy Schiff, "A Great Improvisation: Franklin, France, and the Birth of America" (Henry Holt, 2005)
- Leo Damrosch, "Jean-Jacques Rousseau: Restless Genius" (Houghton Mifflin, 2005)
- Roger Pearson, "Voltaire Almighty: A Life in Pursuit of Freedom" (Bloomsbury, 2005)
- Andrew S. Curran, "Diderot and the Art of Thinking Freely" (Other Press, 2019)

MUSEUM COLLECTIONS (online):
- Musee du Louvre digital collections — https://collections.louvre.fr/
- Paris Musees (Carnavalet etc.) — https://www.parismuseescollections.paris.fr/
- Chateau de Versailles collections — https://collections.chateauversailles.fr/
- Metropolitan Museum of Art — https://www.metmuseum.org/
- National Gallery of Art, Washington — https://www.nga.gov/
- Victoria and Albert Museum — https://collections.vam.ac.uk/
- Bibliotheque nationale de France / Gallica — https://gallica.bnf.fr/
- Wikimedia Commons: 18th-century French portraits — https://commons.wikimedia.org/wiki/Category:18th-century_portrait_paintings_from_France


━━━━━━━━━━━━━━━━━━━━━━━━
TAGS
━━━━━━━━━━━━━━━━━━━━━━━━

enlightenment, french enlightenment, vocabulary, rare english words, vocabulary in context, advanced english vocabulary, audiobook, salon culture, 18th century france, diderot, voltaire, rousseau, dalembert, encyclopedie, french revolution, bastille, paris history, historical fiction, AI generated art, AI narration, claude code, elevenlabs, google gemini, veo 3, text to speech, vocabulary story, learn english, immersive learning


━━━━━━━━━━━━━━━━━━━━━━━━
UPLOAD SETTINGS
━━━━━━━━━━━━━━━━━━━━━━━━

Category: Education
Language: English
License: Creative Commons — Attribution (CC BY)
Visibility: Public
Comments: Enabled
