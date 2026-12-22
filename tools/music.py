#!/usr/bin/env python3
"""The three tunes, written once: -> c64/build/music.inc (SID player
data) and the TUNES line of index.html (Web Audio).
Original music.  A tune: frames (1/50 s) per tick, 3 voices; a voice:
'note:ticks' words, r = rest; 16 ticks a bar."""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEMI = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def num(n):                                # C1 = 1 ... B7 = 84
    if n == 'r': return 0
    m = re.fullmatch(r'([A-G])([#b]?)(\d)', n); return (int(m[3]) - 1) * 12 + SEMI[m[1]] + (m[2] == '#') - (m[2] == 'b') + 1
CH = {'Dm': 'D F A', 'Bb': 'Bb D F', 'C': 'C E G', 'Gm': 'G Bb D', 'A': 'A C# E', 'F': 'F A C', 'Am': 'A C E', 'Em': 'E G B', 'E': 'E G# B', 'D': 'D F# A', 'G': 'G B D', 'Bm': 'B D F#'}
def tones(ch, octave):                     # chord tones upward from the root at that octave
    base = [num(t + '3') for t in CH[ch].split()]; r = (base[0] - 1) % 12 + 1 + 12 * (octave - 1)
    return [r, r + (base[1] - base[0]) % 12, r + (base[2] - base[0]) % 12]
def melody(s): return [(num(w.split(':')[0]), int(w.split(':')[1])) for w in s.split() if w != '|']
def bass(chords, pat):                     # pat: (tone 0-2 or 3 = octave or None, ticks)
    out = []
    for c in chords.split():
        t = tones(c, 2); t.append(t[0] + 12)
        out += [(0 if k is None else t[k], d) for k, d in pat]
    return out
def arp(chords, octave, pat, d):
    out = []
    for c in chords.split():
        t = tones(c, octave); t += [x + 12 for x in t]
        out += [(t[k], d) for k in pat]
    return out
INTRO = 'Dm Dm Bb C Dm Gm A A F C Gm Dm Bb Gm A Dm'
DIED = 'Am Em F E Am Dm E Am'
WON = 'D D D G D A G A G D'
TUNES = dict(
 intro=(7, [melody('D5:6 E5:2 F5:4 E5:4 | D5:4 A4:12 | Bb4:6 C5:2 D5:4 F5:4 | E5:12 r:4 | F5:6 G5:2 A5:4 F5:4 | G5:4 D5:8 Bb4:4 | A4:4 C#5:4 E5:4 G5:4 | F5:2 E5:2 C#5:4 A4:8 |'
                   ' A5:8 F5:4 C5:4 | G5:6 F5:2 E5:8 | D5:4 G5:4 Bb5:4 A5:2 G5:2 | F5:8 A5:8 | D5:4 F5:4 Bb5:6 A5:2 | G5:4 Bb5:4 A5:4 G5:4 | A5:4 E5:4 C#5:4 E5:4 | D5:14 r:2'),
            arp(INTRO, 3, (0, 2, 3, 4, 3, 2, 1, 2), 2), bass(INTRO, ((0, 4), (0, 2), (3, 2), (0, 4), (2, 4)))]),
 died=(10, [melody('E5:8 D5:4 C5:4 | B4:12 r:4 | A4:4 C5:4 F5:8 | E5:8 G#4:8 | C5:6 B4:2 A4:8 | D5:6 C5:2 A4:4 F4:4 | E4:8 G#4:4 B4:4 | A4:14 r:2'),
            arp(DIED, 3, (0, 1, 2, 1), 4), bass(DIED, ((0, 12), (2, 4)))]),
 won=(5, [melody('D5:4 F#5:2 A5:2 D6:8 | A5:2 A5:2 B5:4 A5:8 | F#5:4 G5:2 A5:2 F#5:4 D5:4 | B4:4 D5:2 G5:2 F#5:4 E5:4 | A5:4 B5:2 A5:2 F#5:4 A5:4 | A5:2 G5:2 E5:4 C#5:4 A4:4 |'
                 ' D5:4 E5:2 F#5:2 G5:4 B5:4 | A5:4 G5:2 F#5:2 E5:4 A5:4 | B5:4 A5:2 G5:2 D5:4 G5:4 | F#5:8 D5:2 F#5:2 A5:2 D6:2'),
          arp(WON, 4, (0, 1, 2, 1, 3, 2, 1, 2), 2), bass(WON, ((0, 4), (2, 4), (3, 4), (2, 4)))]))
for n, (f, vs) in TUNES.items():
    ln = [sum(d for _, d in v) for v in vs]
    if len(set(ln)) != 1 or ln[0] % 16: sys.exit('%s: voices differ in length %s' % (n, ln))
    print(n, ln[0] // 16, 'bars, %.0f s' % (ln[0] * f / 50))
if __name__ == '__main__':
    o = []; total = 0
    for n, (f, vs) in TUNES.items():
        for i, v in enumerate(vs):
            b = []; dur = 0
            for k, d in v:
                if d != dur: b.append(0x80 | d); dur = d
                b.append(k)
            b.append(0xFF); total += len(b)
            o.append('%s%d: .byte %s' % (n, i, ','.join(map(str, b))))
    names = list(TUNES); assert max(k for _, vs in TUNES.values() for v in vs for k, _ in v) <= 72
    o.append('tempo: .byte ' + ','.join(str(TUNES[n][0]) for n in names))
    o.append('strlo: .byte ' + ','.join('<%s%d' % (n, i) for n in names for i in range(3)))
    o.append('strhi: .byte ' + ','.join('>%s%d' % (n, i) for n in names for i in range(3)))
    top = [round(440 * 2 ** ((k - 9) / 12 + 2) * 16777216 / 985248) for k in range(12)]     # octave 6, PAL
    o.append('frqlo: .byte ' + ','.join(str(x & 255) for x in top)); o.append('frqhi: .byte ' + ','.join(str(x >> 8) for x in top))
    os.makedirs(R + '/c64/build', exist_ok=True); open(R + '/c64/build/music.inc', 'w').write('\n'.join(o) + '\n')
    js = 'const TUNES = {' + ', '.join("%s: [%d, %s]" % (n, f, ', '.join("'" + ' '.join('%d.%d' % x for x in v) + "'" for v in vs)) for n, (f, vs) in TUNES.items()) + '}; // from tools/music.py'
    p = R + '/index.html'; s = open(p).read(); s2 = re.sub(r'const TUNES = \{.*?\}; // from tools/music.py', lambda m: js, s)
    if s2 != s: open(p, 'w').write(s2)
    print('stream bytes', total, 'highest frequency', max(top)); open(R + '/c64/build/tunes.js', 'w').write(js + '\n')
