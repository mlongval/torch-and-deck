#!/usr/bin/env python3
"""art/src/*.jpg (from Gemini) -> art/*.webp + art/cards.js."""
import json, pathlib, sys
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from carddata import MON_C, MON_S, WEAP, POT

ART = pathlib.Path(__file__).resolve().parent.parent / "art"
for src in sorted((ART / "src").glob("*.jpg")):
    im = Image.open(src).convert("RGB")
    if src.stem == "card-back":
        g = im.convert("L").point(lambda v: 255 if v < 150 else 0)
        im = im.crop(g.getbbox()).resize((350, 490), Image.LANCZOS)
    else:
        im = im.resize((480, 480), Image.LANCZOS)
    im.save(ART / (src.stem + ".webp"), "WEBP", quality=80, method=6)

cards = {}
for s, lst in (("C", MON_C), ("S", MON_S), ("D", WEAP), ("H", POT)):
    for i, (name, desc, _) in enumerate(lst):
        cards[f"{s}{i+2}"] = [name, desc]
(ART / "cards.js").write_text("window.CARDS=" + json.dumps(cards, ensure_ascii=False, indent=0) + ";\n")
print(len(cards), "cards")
