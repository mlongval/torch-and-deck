"""For the small pictures the program itself draws all this (dress() in
main.c, with build/index.h from here), so the packed ones lack it.
What is drawn over the card pictures: border, round corners, and the
value and suit in the corner, drawn to go with the dungeon letters.  frame() gives a
colour for every dot of a picture, or -1 where the painting stays."""
import numpy as np
GLYPH = '''
2: .###. ##.## ...## ..##. .##.. ##... ##### .....
3: ####. #..## ...## .###. ...## #..## ####. .....
4: ...#. ..##. .###. ##.#. ##### ...#. ...#. .....
5: ##### ##... ####. ...## ...## #..## .###. .....
6: ..##. .##.. ##... ####. ##.## ##.## .###. .....
7: ##### #..## ...## ..##. .###. .##.. .##.. .....
8: .###. ##.## ##.## .###. ##.## ##.## .###. .....
9: .###. ##.## ##.## .#### ...## ..##. .##.. .....
T: #.### #.#.# #.#.# #.#.# #.#.# #.#.# #.### .....
J: ..### #..## ...## ...## ...## ##.## .###. .....
Q: .###. ##.## ##.## ##.## ##.## ##.## .###. ...##
K: ##..# ##.#. ###.. ##... ###.. ##.#. ##..# #....
A: ..##. .#.## ##.## ##.## ##### ##.## ##.## #....
S: ..#.. .###. ##### ##### ##.## ..#.. .###. .....
C: .###. .###. ##.## ##### ##.## ..#.. .###. .....
D: ..#.. .###. ##### ##### ##### .###. ..#.. .....
H: ##.## ##### ##### ##### .###. .###. ..#.. .....
'''
G = {l[0]: [[c == '#' for c in r] for r in l[3:].split()] for l in GLYPH.strip().split('\n')}
assert len(G) == 17 and all(len(g) == 8 and all(len(r) == 5 for r in g) for g in G.values())
BLUE, BLACK, WHITE, RED = 6, 0, 1, 2
def frame(cells, card=None):
    w, h = cells * 4, cells * 8; m = np.full((h, w), -1)
    if card is not None:                   # white corner with the value above the suit
        s, r = 'SCDH'[card // 13], card % 13 + 2; ink = RED if s in 'DH' else BLACK
        m[:22, :8] = WHITE
        for y0, g in ((4, G['23456789TJQKA'[r - 2]]), (13, G[s])):
            for y, row in enumerate(g):
                for x, on in enumerate(row):
                    if on: m[y0 + y, x + 2] = ink
    R = 8 if cells < 12 else 14            # 8: all within the corner cell
    X, Y = np.meshgrid(np.arange(w) * 2 + 1, np.arange(h) + .5); qx = np.maximum(np.abs(X - w) - (w - R), 0); qy = np.maximum(np.abs(Y - h / 2) - (h / 2 - R), 0)
    d = np.where((qx > 0) & (qy > 0), np.hypot(qx, qy) - R, np.maximum(np.abs(X - w) - w, np.abs(Y - h / 2) - h / 2))
    m[d > -2.05] = BLACK; m[d > 0] = BLUE
    return m

def slots(card):
    """cell (y, x) of a small picture -> {bit pattern: colour} it must have"""
    red = card // 13 > 1; f = {}
    for y in range(9):
        for x in range(9):
            q = {}
            if x in (0, 8) or y in (0, 8): q[1] = BLACK
            if x in (0, 8) and y in (0, 8): q[2] = BLUE
            if x < 2 and y < 3: q[3 if red else 1] = RED if red else BLACK
            if q: f[y, x] = q
    return f
def header():
    m = frame(9); o = []
    for x in (0, 32):
        for y in range(8): o.append(int(''.join({-1: '00', BLACK: '01', BLUE: '10'}[int(v)] for v in m[y, x:x + 4]), 2))
    assert (m[8:64, 1:35] == -1).all() and (m[2:70, 4:32] == -1).all() and (m[:2, 4:32] == BLACK).all() and (m[8:64, 0] == BLACK).all()
    g = [sum(on << 4 - x for x, on in enumerate(r)) for k in '23456789TJQKASCDH' for r in G[k]]
    a = lambda n, l: 'static const u8 %s[] = {%s};\n' % (n, ','.join(map(str, l)))
    return '/* from tools/index.py: corners (left, right), values 2-A and suits, 8 rows each */\n' + a('corner', o) + a('figure', g)
