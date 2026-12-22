#!/usr/bin/env python3
"""index.html + art/cards.js -> build/tables.h and tables.c
(names, descriptions, fair-daily table), so the C64 deals the same
dailies as the web game."""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../..'; B = H + '/../build'
page = open(R + '/index.html').read()
cards = {k: (n, d) for k, n, d in re.findall(r'"([SCDH]\d+)":\s*\[\s*"([^"]*)",\s*"([^"]*)"', open(R + '/art/cards.js').read())}
block = page[page.index('const SPELLS = {'):]; block = block[:block.index('};')]
sp = {k: (n, d) for k, n, d in re.findall(r"([DH]\d+): \['([^']*)', '([^']*)'\]", block)}
assert len(cards) == 44 and len(sp) == 8
sp['H12'] = (sp['H12'][0], 'A second potion this turn will heal you.')
sp['D14'] = (sp['D14'][0], 'Destroy one monster in the room. It does not use up one of your cards.')
sp['H14'] = ('Resurrection', 'Works on its own: a killing blow leaves you with 1 health.')
cards.update(sp)
fair = re.search(r"const FAIR = '([0-9a-z]+)'", page).group(1)
h = 2166136261
for ch in b'torch-and-deck/': h = ((h ^ ch) * 16777619) & 0xffffffff
names, descs = [], []
for s in 'SCDH':
    for r in range(2, 15):
        n, d = cards[s + str(r)]
        if max(map(len, n.split())) > 12: sys.exit('word too long: ' + n)
        names.append(n); descs.append(d)
open(B + '/tables.h', 'w').write('#define NFAIR %d\n#define HASH0 0x%08XUL\nextern const unsigned char fair[];\nextern const char *const names[];\nextern const char *const descs[];\n' % (len(fair), h))
q = lambda s: '"' + s.replace('"', '\\"') + '"'
open(B + '/tables.c', 'w').write('#include "tables.h"\nconst unsigned char fair[] = {%s};\nconst char *const names[] = {%s};\n' % (
    ','.join(str(int(c, 36)) for c in fair), ',\n'.join(map(q, names))))

# REU image signature (complete) / ours (filled as pictures are read),
# and where to look for the image on an Ultimate (ASCII, DOS OPEN_FILE)
arr = lambda b: '{' + ','.join(map(str, b)) + '}'
paths = [b'torchdeck.reu', b'/Usb0/torchdeck.reu', b'/Usb1/torchdeck.reu', b'/SD/torchdeck.reu', b'/Flash/torchdeck.reu', b'/Temp/torchdeck.reu']
blob = b''.join(bytes((len(p) + 3, 1, 2, 1)) + p for p in paths)
open(B + '/tables.h', 'a').write('extern const unsigned char cartsig[], reusig[], reusig2[], reupaths[];\n#define NPATHS %d\n' % len(paths))
open(B + '/tables.c', 'a').write('const unsigned char cartsig[] = {84,68,49,57};\nconst unsigned char reusig[] = %s;\nconst unsigned char reusig2[] = %s;\nconst unsigned char reupaths[] = %s;\n' % (arr(b'TORCHDECK REU 01'), arr(b'TORCHDECK CACHE1'), arr(blob)))

# how the deck is stacked, and the texts for the endings (shared with the web page)
import json
got = lambda n: json.loads(re.search(r'const %s = (\{.*\});' % n, page).group(1))
rate, notes = got('RATE'), got('NOTES')
assert sorted(map(len, rate['T'])) == [44] * 3 and len(rate['q']) == 9
NOTE = 'near daily bare norun cruel half thirst again wbig whair wcruel wday'.split()
assert sorted(NOTE) == sorted(notes)
open(B + '/tables.h', 'a').write('extern const signed char rateweight[];\nextern const int ratetenth[];\nextern const char *const notes[];\nextern const char *const pages[];\nenum { %s };\n' % ', '.join('N_' + n.upper() for n in NOTE))
open(B + '/tables.c', 'a').write('const signed char rateweight[] = %s;\nconst int ratetenth[] = %s;\n' % (arr(sum(rate['T'], [])), arr(rate['q'])))

# How to play: pages of (first row, paragraphs)
PAGES = [
 (14, ['Go down through the whole deck alive. You start with 20 health, the most there is.',
       'Spades and clubs are monsters, as strong as their rank: J 11, Q 12, K 13, A 14.',
       'Diamonds are weapons. Hearts are potions: the first one in a room heals you.',
       'Play with spells, and the red face cards join in.']),
 (2, ['Each room has 4 cards. Take 3 of them, one at a time. The 4th stays for the next room.',
      'Or run: the whole room goes under the deck. Not twice in a row, and not after taking a card.',
      "Bare hands: you take the monster's full strength as damage.",
      "With a weapon: only what is above the weapon's strength. It dies either way.",
      'But after a kill, a weapon can only strike monsters as weak as that one, or weaker. Save it for the right moment.',
      'A new weapon throws away the old one and its kills.',
      'Score: the health you have left. If you fall: minus the strength of every monster still in the dungeon.']),
 (2, ['Spells are our own addition, not part of Scoundrel: eight red face cards in the deck.',
      'Taking one counts as a card. Keep up to 2. Casting is free, whenever you like.',
      'The daily dungeon is the same for everyone that day, and has been checked: it can be won.',
      'Joystick in port 2, or the cursor keys and RETURN.',
      '1 to 4: pick a card. R: run. U: undo. V: look closer. M: menu. Left arrow: back.']),
 (5, ['A single player rogue-like card game invented by', 'Zach Gage and Kurt Bieg',
      'Version 1.0, August 15th, 2011.',
      'The classic rules are entirely theirs. Thank you both for a wonderful game! This is an unofficial fan version, not approved by them.',
      'Torch and deck: Michael Longval and Claude. Pictures: Google Gemini.',
      'Free software, GNU GPL 3: github.com/mlongval/torch-and-deck']),
]
def rows(t):                               # as wrap() in main.c does it
    n, x = 1, 0
    for w in t.split():
        if x and x + len(w) + 1 > 40: n += 1; x = len(w)
        else: x += len(w) + (x > 0)
    return n
# Packed by letter pairs: codes $60-$BF stand for two letters or codes (_hot in hw.s)
import collections
pet = lambda t: bytes(ord(c) - 32 if c.islower() else ord(c) + 128 if c.isupper() else ord(c) for c in t.replace('"', "'"))
T = {'d%d' % i: [pet(d)] for i, d in enumerate(descs)}
T.update({'n%d' % i: [pet(notes[n])] for i, n in enumerate(NOTE)})
T.update({'p%d' % i: [pet(t) for t in ps] for i, (y, ps) in enumerate(PAGES)})
pairs = []
for code in range(0x60, 0xC0):
    n = collections.Counter()
    for l in T.values():
        for t in l:
            i = 0
            while i < len(t) - 1:
                n[t[i:i + 2]] += 1; i += t[i] == t[i + 1]
                i += 1
    best = min(n, key=lambda k: (-n[k], k)); pairs.append(best)
    for l in T.values(): l[:] = [t.replace(best, bytes([code])) for t in l]
bl = lambda b: '.byte ' + ','.join(map(str, b))
o = ['        .export _descs, _notes, _pages, pairs, gothic', '        .rodata']
o += ['_descs: .addr ' + ','.join('d%d' % i for i in range(52)), '_notes: .addr ' + ','.join('n%d' % i for i in range(12)), '_pages: .addr ' + ','.join('p%d' % i for i in range(4))]
o += ['        .segment "COLD"', '        .incbin "../art/torch-c64.bin"      ; first: the VIC shows them from $D000 (sprite block $40)', 'gothic: .incbin "build/gothic.bin"', 'pairs:  ' + bl(b''.join(pairs))]
for k, l in T.items():
    if k[0] != 'p': o.append('%s: %s' % (k, bl(l[0] + b'\0'))); continue
    y, ps = PAGES[int(k[1])]
    if y + sum(map(rows, ps)) > 24: sys.exit('help page %s is too long' % k)
    o.append('%s: .byte %d,0' % (k, y)); o += ['        ' + bl(bytes([rows(t)]) + c + b'\0') for t, c in zip(ps, l)]; o.append('        .byte 0')
open(B + '/cold.s', 'w').write('\n'.join(o) + '\n')
