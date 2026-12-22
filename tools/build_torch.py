#!/usr/bin/env python3
"""art/src/torch_sprite_sheet.png (six torches, transparent) ->
art/torch.webp   the six frames side by side, 160x580 each at half size
art/torch-c64.bin  14 multicolour sprites: 6 frames x 2 (flame, basket),
                 then the two of the handle, the same in every frame
Needs numpy and pillow."""
import os, sys
import numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
im = Image.open(R + '/art/src/torch_sprite_sheet.png').convert('RGBA')
MID = [124, 372, 621, 870.5, 1120, 1368.5]            # centre of each handle
a = np.array(im).astype(float)
a[a[..., 3] < 24] = 0
clean = Image.fromarray(a.astype('uint8'))
W, H, TOP = 164, 580, 28
strip = Image.new('RGBA', (6 * W // 2, H // 2))
cuts = []
for i, m in enumerate(MID):
    f = clean.crop((int(m - W / 2), TOP, int(m - W / 2) + W, TOP + H)); cuts.append(f)
    strip.paste(f.resize((W // 2, H // 2), Image.LANCZOS), (i * W // 2, 0))
strip.save(R + '/art/torch.webp', quality=86, method=6)
# C64: 12 x 84 dots; two colours shared by all sprites, one of its own each
RGB = {1: (255, 243, 170), 7: (220, 214, 90), 8: (190, 104, 40), 9: (96, 64, 8), 12: (124, 124, 124)}
OWN = [1, 12, 12, 9]; BITS = {7: '01', 8: '11'}
def lab(c):
    c = np.asarray(c, float) / 255; c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    x = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [.9505, 1, 1.089]
    x = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116); return np.stack([116 * x[..., 1] - 16, 500 * (x[..., 0] - x[..., 1]), 200 * (x[..., 1] - x[..., 2])], -1)
out = []; art = []
for n, f in enumerate(cuts):
    d = np.array(f).astype(float); al = d[..., 3:] / 255; rows = []
    for y in range(84):
        r = ''
        for x in range(12):
            sl = np.s_[y * H // 84:(y + 1) * H // 84, x * W // 12:(x + 1) * W // 12]
            w = al[sl]; ink = d[sl][..., :3]; lit = w[..., 0] * (ink.max(-1) > 70)      # outlines do not count: black is the background
            if lit.mean() < .38: r += '..'; continue
            c = np.minimum(255, (ink * lit[..., None]).sum((0, 1)) / lit.sum() * (1.3 if y > 41 else 1.1))
            pal = [7, 8, OWN[y // 21]]; L = lab(np.array([RGB[p] for p in pal])); e = ((L - lab(c)) ** 2 * [.3, 1.6, 1.6]).sum(-1); r += str(pal[int(e.argmin())]).rjust(2, '.')
        rows.append(r)
    art.append(rows)
    for s in range(4):
        if s < 2 or n == 5:
            b = bytearray()
            for r in rows[s * 21:s * 21 + 21]:
                v = ''.join('00' if p == '..' else BITS.get(int(p.strip('.')), '10') for p in (r[i:i + 2] for i in range(0, 24, 2))); b += int(v, 2).to_bytes(3, 'big')
            out.append(bytes(b) + b'\0')
open(R + '/art/torch-c64.bin', 'wb').write(b''.join(out))
print('torch.webp', os.path.getsize(R + '/art/torch.webp'), 'bytes; C64 sprites', len(out))
if '-v' in sys.argv: print('\n'.join('  '.join(''.join({'..': '  ', '.1': '##', '.7': 'yy', '.8': 'oo', '12': '%%', '.9': 'bb'}[r[i:i + 2]] for i in range(0, 24, 2)) for r in (art[k][y] for k in (0, 1, 3))) for y in range(84)))
