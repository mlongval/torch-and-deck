#!/usr/bin/env python3
"""Card art -> C64 multicolour pictures.  Needs pillow + numpy.

  convart.py            writes build/small.bin and build/big.bin
small: 52 x 810 bytes, 9x9 cells  (648 bitmap, 81 screen, 81 colour)
bare:  the same without what dress() in main.c draws; this one is packed
big:   52 x 4410 bytes, 21x21 cells (3528 bitmap, 441, 441)
Order: index = suit*13 + rank-2, suits S C D H (as the game deals).
Background colour 1 (white); 01 = screen high, 10 = low, 11 = colour RAM.
"""
import itertools, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import index
from PIL import Image, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', '..', 'art', 'src')
OUT = os.path.join(HERE, '..', 'build')
PAL = np.array([[0,0,0],[255,255,255],[0x81,0x33,0x38],[0x75,0xce,0xc8],[0x8e,0x3c,0x97],[0x56,0xac,0x4d],
 [0x2e,0x2c,0x9b],[0xed,0xf1,0x71],[0x8e,0x50,0x29],[0x55,0x38,0x00],[0xc4,0x6c,0x71],[0x4a,0x4a,0x4a],
 [0x7b,0x7b,0x7b],[0xa9,0xff,0x9f],[0x70,0x6d,0xeb],[0xb2,0xb2,0xb2]], float)
M = np.array([[.299,.587,.114],[-.169,-.331,.5],[.5,-.419,-.081]]) * np.array([[1.0],[1.1],[1.1]])
PY = PAL @ M.T
COMBO = np.array([(1,)+c for c in itertools.combinations([i for i in range(16) if i != 1], 3)])
SUIT = 'SCDH'

def picture(i):
    s, r = SUIT[i // 13], i % 13 + 2
    f = ('spell-' + s if s in 'DH' and r > 10 else {'S':'monster-S','C':'monster-C','D':'weapon-D','H':'potion-H'}[s]) + '-%02d.jpg' % r
    im = Image.open(os.path.join(ART, f)).convert('RGB')
    # paper -> white, then a little more contrast and colour
    a = np.asarray(im, float); paper = np.percentile(a.reshape(-1, 3), 90, axis=0)
    a = np.clip(a / np.maximum(paper, 120) * 255, 0, 255)
    im = Image.fromarray(a.astype('uint8'))
    return ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.15)).enhance(1.35)

def convert(im, cells, dith, high=0, over=None, fix=None):
    high = high or cells; w, h = cells * 4, high * 8
    a = np.asarray(im.resize((w, h), Image.LANCZOS), float) @ M.T
    dist = ((a[:, :, None, :] - PY[None, None]) ** 2).sum(-1)     # h,w,16
    choice = np.zeros((high, cells, 4), int)
    if over is None: over = np.full((h, w), -1)
    for cy in range(high):
        for cx in range(cells):
            q = dist[cy*8:cy*8+8, cx*4:cx*4+4].reshape(32, 16)
            o = over[cy*8:cy*8+8, cx*4:cx*4+4].reshape(32); must = set(o.tolist()) - {-1, 1} | set((fix or {}).get((cy, cx), {}).values()); q[o >= 0] = 0
            cost = q[:, COMBO].min(-1).sum(0)
            for c in must: cost[~(COMBO == c).any(1)] = 1e12
            choice[cy, cx] = COMBO[cost.argmin()]
            q[o >= 0] = 1e9; q[o >= 0, o[o >= 0]] = 0
            for n, c in (fix or {}).get((cy, cx), {}).items():      # each to its own bit pattern
                l = choice[cy, cx]; k = 1 + list(l[1:]).index(c); l[[n, k]] = l[[k, n]]
            use = q[:, choice[cy, cx]].argmin(-1)                 # unused colours -> 0, packs better
            for n in (1, 2, 3):
                if not (use == n).any() and (dith == 0 or (o >= 0).all()): choice[cy, cx, n] = 0
    bits = np.zeros((h, w), int); e = a.copy(); err = 0.
    for y in range(h):
        for x in range(w):
            c = choice[y//8, x//4]; v = e[y, x]
            if over[y, x] >= 0: bits[y, x] = list(c).index(over[y, x]); continue
            n = int(((PY[c] - v) ** 2).sum(-1).argmin()); bits[y, x] = n
            d = np.clip(v - PY[c[n]], -60, 60) * dith; err += ((a[y, x] - PY[c[n]]) ** 2).sum()
            for dx, dy, k in ((1,0,7),(-1,1,3),(0,1,5),(1,1,1)):
                if 0 <= x+dx < w and y+dy < h: e[y+dy, x+dx] += d * k / 16
    bare = np.where(over >= 0, 0, bits)
    if fix is not None:                    # colours nobody uses: as in the cell above, packs better
        last = np.zeros(4, int)
        for cx in range(cells):
            for cy in range(high):
                b = bare[cy*8:cy*8+8, cx*4:cx*4+4]
                for n in (1, 2, 3):
                    if not (b == n).any() and n not in fix.get((cy, cx), {}): choice[cy, cx, n] = last[n]
                last = choice[cy, cx]
    def data(bits):
      bm = bytearray(); sc = bytearray(); co = bytearray()
      for cy in range(high):
        for cx in range(cells):
            for y in range(8):
                p = bits[cy*8+y, cx*4:cx*4+4]; bm.append(int(p[0]<<6 | p[1]<<4 | p[2]<<2 | p[3]))
            c = choice[cy, cx]; sc.append(int(c[1]<<4 | c[2])); co.append(int(c[3]))
      return bytes(bm + sc + co)
    return data(bits), (err / (w*h)) ** .5, data(bare)

def one(i):
    im = picture(i)
    return convert(im, 9, .45, 0, index.frame(9, i), index.slots(i)), convert(im, 21, .7, 0, index.frame(21))

if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: r = list(ex.map(one, range(52)))
    open(OUT + '/small.bin', 'wb').write(b''.join(x[0][0] for x in r))
    open(OUT + '/big.bin', 'wb').write(b''.join(x[1][0] for x in r))
    open(OUT + '/bare.bin', 'wb').write(b''.join(x[0][2] for x in r))
    open(OUT + '/index.h', 'w').write(index.header())
    print('rms error small %.0f  big %.0f' % tuple(sum(x[j][1] for x in r)/52 for j in (0, 1)))
