#!/usr/bin/env python3
"""art/src/torch_and_deck_banner.png -> art/banner.webp (web title) and
art/banner-c64.bin (320 x 152: 6080 bitmap, 760 screen, 760 colour).
Needs numpy and pillow."""
import os, sys
import numpy as np
from PIL import Image, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/c64/tools')
import convart
im = Image.open(R + '/art/src/torch_and_deck_banner.png').convert('RGBA')
a = np.array(im); a[a[..., 3] < 24] = 0; im = Image.fromarray(a)
b = im.crop((76, 84, 1276, 650)); b.resize((1000, round(1000 * b.height / b.width)), Image.LANCZOS).save(R + '/art/banner.webp', quality=86, method=6)
w = 1192; h = round(w * 152 / 320); x, y = 676 - w // 2, 367 - h // 2
black = Image.new('RGBA', (w, h), (0, 0, 0, 255)); black.alpha_composite(im.crop((x, y, x + w, y + h)))
p = ImageEnhance.Color(ImageEnhance.Contrast(black.convert('RGB')).enhance(1.2)).enhance(1.3)
d, err, _ = convart.convert(p, 40, .5, 19)
assert len(d) == 7600; open(R + '/art/banner-c64.bin', 'wb').write(d)
print('banner.webp', os.path.getsize(R + '/art/banner.webp'), 'bytes; C64 rms error %.0f' % err)
