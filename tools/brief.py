#!/usr/bin/env python3
"""Build the Gemini image brief (Markdown + HTML page) from one list."""
import html, json, textwrap, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

STYLE = (
 "Style for every image: a dark-fantasy storybook illustration in "
 "bold ink line-work with flat colour and light cross-hatching, like a "
 "hand-printed woodcut tinted with watercolour. One subject only, "
 "centred, seen whole, filling about 80% of the frame, with a strong, "
 "readable silhouette that still reads when shrunk to 120 pixels wide. "
 "Background: plain flat warm ivory (#F4EFE3), no scenery, no floor, "
 "no frame, no border, no card outline, no text, no letters, no "
 "numbers, no watermark. Light from the upper left, a soft shadow "
 "under the subject. Square 1:1, 1024 x 1024 pixels. Limited palette: "
 "deep charcoal ink, bone white, rust brown, steel blue, and one "
 "accent colour per subject. Menacing but not gory: no blood, no "
 "wounds. Original designs only, not based on any existing game, "
 "film or book character."
)

import sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from carddata import MON_C, MON_S, WEAP, POT, EXTRA

RANK = {11: "J", 12: "Q", 13: "K", 14: "A"}
items = []
for suit, fam, lst in (("C", "Beast (clubs)", MON_C), ("S", "Undead and dark folk (spades)", MON_S)):
    for i, (n, d, p) in enumerate(lst):
        r = i + 2
        lvl = ("weak" if r <= 5 else "dangerous" if r <= 10 else "deadly")
        items.append(dict(group="Monsters: " + fam, file=f"monster-{suit}-{r:02d}.png",
            card=f"{RANK.get(r, r)}{'♣' if suit=='C' else '♠'}", name=n, desc=d,
            prompt=f"{p}. Power {r} of 14: {lvl}; the higher the power, the bigger and more fearsome it should look."))
for i, (n, d, p) in enumerate(WEAP):
    r = i + 2
    items.append(dict(group="Weapons (diamonds)", file=f"weapon-D-{r:02d}.png", card=f"{r}♦",
        name=n, desc=d, prompt=f"{p}, shown on its own, angled diagonally from lower left to upper right. Strength {r} of 10: the higher, the finer and heavier it looks."))
for i, (n, d, p) in enumerate(POT):
    r = i + 2
    items.append(dict(group="Potions (hearts)", file=f"potion-H-{r:02d}.png", card=f"{r}♥",
        name=n, desc=d, prompt=f"{p}, standing upright. Strength {r} of 10: the bottle gets bigger, fuller and brighter as strength rises."))
for f, n, d, p in EXTRA:
    items.append(dict(group="Optional", file=f + ".png", card="", name=n, desc=d, prompt=p))

def full(it):
    return f"{STYLE}\n\nSubject: {it['name']} — {it['prompt']}"

INTRO = """\
What this is: 44 pictures for a one-player dungeon card
game played in the browser (rules of "Scoundrel"). Each
card of a 44-card deck shows one picture in its middle:
26 monsters, 9 weapons, 9 potions. Cards are small on a
phone (about 90-150 px wide), so every picture must read
as a clear silhouette at a glance.

The idea: an old, hand-made dungeon storybook. Ink and
woodcut lines, flat muted colours, ivory paper. Spooky
and fun, never gory. All 44 must look like one set.

How to use with Gemini (one picture per message works
best):
1. Send the first prompt (Sewer rat). Regenerate until
   you like the style.
2. For every next picture, attach that first approved
   picture and start the message with: "Match the style,
   line weight, palette and background of the attached
   image exactly." then paste the prompt.
3. Save each picture under the file name given, into
   ~/Projects/Scoundrel/art/ (PNG or JPEG, 1024 x 1024).
   Claude then shrinks them to 512 px WebP and puts them
   on the cards.

Colour note: types and strengths must differ by shape
and size, never by colour alone, so colour-blind players
(blue vs yellow, red vs green) can tell them apart.
"""

md = ["# Torch and deck — picture list for Gemini", "", INTRO,
      "## Style block (part of every prompt)", "", "\n".join(textwrap.wrap(STYLE, 60)), ""]
grp = None
for it in items:
    if it["group"] != grp:
        grp = it["group"]; md += [f"## {grp}", ""]
    md += [f"### {it['card']} {it['name']} — `{it['file']}`".replace("###  ", "### "), ""]
    if it["desc"]: md += [f"In-game text: {it['desc']}", ""]
    md += ["Prompt:", "", "\n".join(textwrap.wrap("Subject: " + it["prompt"], 60)), ""]
(ROOT / "gemini-image-brief.md").write_text("\n".join(md))

data = json.dumps([dict(it, full=full(it)) for it in items], ensure_ascii=False).replace("</", "<\\/")
page = (ROOT / "tools" / "brief-template.html").read_text()
page = page.replace("/*DATA*/[]", data).replace("<!--INTRO-->", html.escape(INTRO).replace("\n\n", "</p><p>"))
(ROOT / "brief.html").write_text(page)
print(len(items), "items")
