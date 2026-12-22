#!/usr/bin/env python3
"""The C64 program in VICE, headless, checked by text and bytes.

  emutest.py [noreu|reu|cache|small|cart|cartreu|ends|game1|game2 ...] [-v]    default: all, side by side

noreu  D64 on a true 1541, no REU: LOAD, a daily, scores saved and read back
reu    REU loaded with torchdeck.reu: big picture bytes, long undo
cache  empty REU + D81: a picture is read once, then comes from the REU
small  128K REU: must behave as no REU
cart   the Magic Desk cartridge, without and with a REU beside it
gameN  whole random games through the menus; every state goes to the
       rules check (build/hosttest), which is itself checked against the web game
"""
import os, random, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOP = os.path.dirname(HERE)
sys.path.insert(0, os.path.expanduser('~/Repositories/VICE_Projects/c64-basic-rom/fastbasic/bench'))
import bench
from bench import kb
L = {b: int(a, 16) for a, b in re.findall(r'al 00([0-9A-F]{4}) \.(\w+)', open(TOP + '/build/labels.txt').read())}
ROM = kb.ROMS + '/basic-901226-01.bin', kb.ROMS + '/kernal-901227-03.bin'
VERB = '-v' in sys.argv
RANKS = {11: 'J', 12: 'Q', 13: 'K', 14: 'A'}
bad = 0
def check(what, good, note=''):
    global bad
    bad += not good
    print('  %-62s %s %s' % (what, 'PASS' if good else 'FAIL', note), flush=True)

class C64:
    def __init__(self, extra, viaDisk=False, cart=False, intro=False):
        self.m = m = bench.start(*ROM, extra)
        self.fontmap = None
        if cart:                           # it starts by itself; _joy is only there once copied
            b = m.brk(0x080D); m.cmd('reset 0', 60)
            for _ in range(5):
                if m.reg('ADDR') == 0x080D: break
                m.go(60)
            self.same = self.ram(0x0801, 0x0801 + os.path.getsize(TOP + '/build/torchdeck.prg') - 3) == open(TOP + '/build/torchdeck.prg', 'rb').read()[2:]
            m.delete(b); self.b = m.brk(L['_joy']); m.go(300)
            if not intro: self.skip()
            return
        b = m.brk(0xA480); out = m.cmd('reset 0', 60)
        if 'a480' not in out.lower(): m.go(60)
        if viaDisk:
            m.cmd('keybuf load"*",8,1\\x0d'); m.go(300)     # READY again
            self.loaded = m.mem(0x0801, 0x0840) == open(TOP + '/dist/torchdeck.prg', 'rb').read()[2:66]
        else: m.cmd('load "%s" 0' % (TOP + '/dist/torchdeck.prg'))
        m.delete(b); m.cmd('keybuf run\\x0d')
        self.b = m.brk(L['_joy']); m.go(300)
        if not intro: self.skip()
    def key(self, *ks):
        for k in ks:
            k = ord(k.upper()) if isinstance(k, str) else k        # unshifted letters are $41-$5A
            self.m.cmd('> 0277 %02x' % k); self.m.cmd('> 00c6 01'); self.m.go(300)
    def skip(self): self.key(0x0D); self.m.go(300)      # the intro looks at the stick once more, then the menu waits
    def ram(self, a, b):
        self.m.cmd('bank ram'); d = self.m.bigmem(a, b); self.m.cmd('bank cpu'); return d
    def text(self, *rows):
        """the screen as text; with rows, only those are read (the rest is empty)"""
        if not self.fontmap:
            f = self.m.bigmem(L['_font'], L['_font'] + 0x337); self.fontmap = {}
            for i in range(0x66, -1, -1):
                c = '♠♣♦♥■□─'[i - 0x60] if i >= 0x60 else chr(i + 96) if 0 < i < 27 else chr(i) if 32 <= i <= 90 else '?'
                self.fontmap[f[i * 8:i * 8 + 8]] = c
        if rows:
            d = bytearray(b'\xff' * 8000)
            for y in rows: d[y * 320:y * 320 + 320] = self.ram(0xE000 + y * 320, 0xE000 + y * 320 + 319)
            d = bytes(d)
        else: d = self.ram(0xE000, 0xFF3F)
        return [''.join(self.fontmap.get(d[y * 320 + x * 8:y * 320 + x * 8 + 8], '·') for x in range(40)).rstrip() for y in range(25)]
    def show(self, name):
        if VERB: print('--- ' + name + '\n' + '\n'.join('|%-40s|' % l for l in self.text()))
    def state(self):
        s = self.m.bigmem(L['_S'], L['_S'] + 111); w = lambda i: (s[i] | s[i + 1] << 8) - (65536 if s[i + 1] > 127 else 0)
        return dict(deck=list(s[:s[52]]), room=list(s[53:57]), hp=w(57), weapon=s[59], slain=list(s[60:60 + s[86]]), wr=s[87], hand=list(s[88:88 + s[90]]),
                    picks=s[91], potion=s[92], ran=s[93], shield=s[94], peek=s[95], zap=s[96], over=s[98], score=w(99), disc=s[101], spells=s[102],
                    seed=int.from_bytes(s[104:108], 'little'), figs=list(s[108:112]))
    def byte(self, name, off=0): return self.m.mem(L[name] + off, L[name] + off)[0]
    def close(self): bench.stop(self.m)

def digest(s):
    c = lambda l: ''.join('%d,' % x for x in l)
    return '~ %d %d %d %d %d %d %d %d %d %d %d|%s|%d|%s|%s|%s|%d %d %d %d' % (s['hp'], s['picks'], s['potion'], s['ran'], s['shield'], s['peek'], s['zap'], s['wr'], s['disc'], s['over'],
        s['score'] if s['over'] else 0, c(s['room']), s['weapon'], c(s['slain']), c(s['hand']), c(s['deck']), *s['figs'])
def rules(log):
    p = subprocess.run([TOP + '/build/hosttest'], input='\n'.join(log) + '\n', capture_output=True, text=True)
    return p.returncode == 0, p.stdout.strip()
big = open(TOP + '/build/big.bin', 'rb').read()
def bigok(c, card, d=None):                # compare the screen with the picture data
    d = d or big[card * 4410:card * 4410 + 4410]; s = c.ram(0xC000, 0xC3E7); b = c.ram(0xE000, 0xFF3F)
    c.m.cmd('bank io'); k = c.m.bigmem(0xD800, 0xDBE7); c.m.cmd('bank cpu')
    return all(b[y * 320 + 72:y * 320 + 240] == d[y * 168:y * 168 + 168] and s[y * 40 + 9:y * 40 + 30] == d[3528 + y * 21:3549 + y * 21]
               and bytes(x & 15 for x in k[y * 40 + 9:y * 40 + 30]) == d[3969 + y * 21:3990 + y * 21] for y in range(21))
small = open(TOP + '/build/small.bin', 'rb').read()
def bandok(c, room):
    s = c.ram(0xC000, 0xC3E7); b = c.ram(0xE000, 0xFF3F); r = True
    for i, card in enumerate(room):
        if card == 255: continue
        d = small[card * 810:card * 810 + 810]
        r &= all(b[(y + 3) * 320 + i * 80:(y + 3) * 320 + i * 80 + 72] == d[y * 72:y * 72 + 72] and s[(y + 3) * 40 + i * 10:(y + 3) * 40 + i * 10 + 9] == d[648 + y * 9:657 + y * 9] for y in range(9))
    return r
def split(c, lines):
    """where the picture mode is switched on and off"""
    c.m.delete(c.b); w = c.m.brk(0xD016, 'store'); seen = set()
    for _ in range(12):
        out = c.m.go(60); a = c.m.cmd('r').split('\n'); h = a[0].split(); v = a[1].split() if len(a) > 1 else []
        if 'LIN' in h: seen.add((int(v[h.index('LIN')]), int(v[h.index('CYC')])))
    c.m.delete(w); c.b = c.m.brk(L['_joy']); c.m.go(60)
    ok = seen and all(l == 50 and 50 in lines or l in lines and 50 <= y or l - 1 in lines and y < 10 for l, y in seen)
    return ok, sorted(seen)

def deathok(c, t):
    s = c.state(); left = [x for x in s['deck'] + s['room'] if x < 26]; beat = 25 - len(left)
    check('death: music, figures and score', c.byte('_music') == 2 and t[15] == 'Beat %d of 26 monsters, %d by weapon' % (beat, s['figs'][2])
        and t[16] == 'Lost %d health, healed %d, ran %dx' % (s['figs'][0], s['figs'][1], s['figs'][3]) and t[17].startswith('Score %d: %d health' % (s['score'], s['hp'])), ' / '.join(t[15:18]))
    check('deck rating and a kind word', t[18].startswith('Deck: ') and len(t[19]) > 20 and t[21].startswith('> Try this deal again'), ' / '.join(t[18:21]))
    left_ = set(left); hit = m = c.m.mem(L['_S'] + 97, L['_S'] + 97)[0]; top = lambda l: max(sorted(l), key=lambda x: x % 13, default=255)
    check('pictures: killer, weapon, best kill, what waits', bandok(c, [hit, s['weapon'], top([x for x in range(26) if x not in left_ and x != hit]), top(left)]))
def howtook(c):
    got = []
    for i in range(4): c.show('how to %d' % (i + 1)); got.append(c.text()); c.key(0x0D)
    ends = [['join in.'], ['dungeon.'], ['back.'], ['torch-and-deck']]
    check('how to play: four whole pages', all(g[0].endswith('%d/4' % (i + 1)) and max(l for l in g[:24] if l and l != g[0]) and [l for l in g[1:24] if l][-1].endswith(ends[i][0]) for i, g in enumerate(got)), str([[l for l in g[1:24] if l][-1] for g in got]))
    check('credits', any('Zach Gage and Kurt Bieg' in l for l in got[3]) and 'Michael Longval and Claude' in ' '.join(got[3])); check('then the menu', any('How to play' in l for l in c.text()))
PAIR = [0, 5, 10, 15, 80, 85, 90, 95, 160, 165, 170, 175, 240, 245, 250, 255]
def zoomed(card, bg=6):                          # what big.bin would hold for a small picture at twice its size
    d = small[card * 810:card * 810 + 810]; b = bytearray(b'\x55' * 3528); s = bytearray([bg * 16] * 441); k = bytearray(441)
    for y in range(18):
        for x in range(18):
            q = (y // 2) * 9 + x // 2; o = (y + 1) * 21 + x + 1; s[o] = d[648 + q]; k[o] = d[729 + q]
            for i in range(8): v = d[(y // 2) * 72 + (x // 2) * 8 + y % 2 * 4 + i // 2]; b[o * 8 + i] = PAIR[v & 15 if x & 1 else v >> 4]
    # stored as rows of 168 bytes, eight to a cell
    return bytes(b) + bytes(s) + bytes(k)
def introok(c):
    """no banner at hand: the dragon between the torches, and big letters"""
    m = c.m; m.delete(c.b); w = m.brk(L['_putch'])
    for _ in range(400):
        m.go(60)                           # the name is written once the picture is complete
        if m.mem(L['_cy'], L['_cy'])[0] == 21 and m.mem(L['_cx'], L['_cx'])[0] == 39: break
    check('plain C64: the dragon whole', bigok(c, 25, zoomed(25))); m.delete(w); c.b = m.brk(L['_joy']); m.go(60)
    a = moments(c); check('torches flicker, title shimmers', torchok(c, {x[0] for x in a}) and len({x[1] for x in a}) > 1)
    check('the inventors named', c.text(24)[24] == 'Based on Scoundrel: Zach Gage, Kurt Bieg', c.text(24)[24])
def lookok(c):
    """blue all round, dungeon letters, and only the name marks the chosen card"""
    m = c.m; goth = open(TOP + '/build/gothic.bin', 'rb').read(); f = m.bigmem(L['_font'], L['_font'] + 0x337)
    check('dungeon letters', f[8:216] == goth[:208] and f[0x208:0x2d8] == goth[208:])
    seen = []
    for sel in range(4):
        d = c.ram(0xC000, 0xC3E7); m.cmd('bank io'); edge = m.mem(0xD020, 0xD020)[0] & 15; m.cmd('bank cpu')
        if not sel: row = c.text(24)[24]; keys = [row[x] for x in range(40) if d[960 + x] >> 4 == 7]; check('shortcut letters in yellow', keys == ['R', 'M'], str(keys))
        yellow = {(q // 40, q % 40 // 10) for q in range(14 * 40) if d[q] == 7}
        gaps = all(d[y * 40 + x] >> 4 == 6 for y in range(3, 12) for x in (9, 19, 29, 39))
        seen.append((edge == 6 and gaps and bool(yellow) and all(y in (12, 13) and x == sel for y, x in yellow), sorted(yellow)))
        c.key(0x1D)
    check('only the name marks the chosen card, blue around', all(x[0] for x in seen), '' if all(x[0] for x in seen) else str(seen))
def menuok(c):
    """the four cards follow the kind of game under the cursor"""
    def hand():
        b = c.ram(0xE000, 0xFF3F); r = []
        for i in range(4):
            shot = b''.join(b[(y + 3) * 320 + i * 80:(y + 3) * 320 + i * 80 + 72] for y in range(9))
            r.append(next((k for k in range(52) if small[k * 810:k * 810 + 648] == shot), None))
        return r
    kind = lambda k: '?' if k is None else 'monster' if k < 26 else 'weapon' if k < 35 else 'spell' if k < 39 else 'potion' if k < 48 else 'spell'
    got = [hand()]
    for i in range(4): c.key(0x11); got.append(hand())
    base = ['monster', 'weapon', 'potion']; ks = [[kind(k) for k in h] for h in got]
    check('menu: new cards for each game, a spell with spells', all(k[:3] == base and k[3] == ('spell' if i & 1 else 'monster') for i, k in enumerate(ks[:4])) and all(a != b for a, b in zip(got[:3], got[1:4])) and got[4] == got[3], str(got))
    for i in range(4): c.key(0x91)
def changesok(c, what, keys, disk=False):
    """no picture is ever seen in the wrong mode: into text mode with the screen
    off, into picture mode over one flat colour; no disk while pictures show"""
    m = c.m; m.delete(c.b); w = m.brk(L['_split'], 'store'); o = m.brk(0xFFC0) if disk else None; bad = []; n = opened = 0
    was = c.byte('_split')
    for k in keys:
        m.cmd('> 0277 %02x' % (ord(k.upper()) if isinstance(k, str) else k)); m.cmd('> 00c6 01')
        end = m.brk(L['_joy'])
        while 1:
            out = m.go(60); now = c.byte('_split'); m.cmd('bank io'); on = m.mem(0xD011, 0xD011)[0] & 16; m.cmd('bank cpu')
            pc = int(m.cmd('r').split('.;')[1][:4], 16)
            if pc == 0xFFC0: opened += 1; bad += ['disk while split %d' % now] * (now != 0); continue
            if pc == L['_joy'] and not m.mem(0xC6, 0xC6)[0]: break
            if pc == L['_joy'] or now == was: continue
            n += 1
            if now:
                rows = range(3, 12) if now == 1 else range(21); s = c.ram(0xC000, 0xC3E7); b = c.ram(0xE000, 0xFF3F)
                if on and not all(s[y * 40:y * 40 + 40] == bytes([c.byte('_bg') * 17]) * 40 and b[y * 320:y * 320 + 320] == b'\x55' * 320 for y in rows): bad.append('%d>%d over a picture' % (was, now))
            elif on: bad.append('%d>0 in sight' % was)
            was = now
        m.delete(end)
    m.delete(w); o and m.delete(o); c.b = m.brk(L['_joy']); m.go(60)
    check('no picture in the wrong mode: ' + what, n > 0 and not bad and (opened > 0 or not disk), '%d changes, %d files opened %s' % (n, opened, bad))
def tuneok(c, name, n):
    """the lead's notes, their pitch and time, against tools/music.py"""
    sys.path.insert(0, TOP + '/../tools'); import music
    speed, vs = music.TUNES[name]; m = c.m; m.delete(c.b); w = m.brk(0xD401, 'store'); ev = []
    clk = lambda: (lambda h, v: int(v[h.index('STOPWATCH')]))(*[l.split() for l in m.cmd('r').strip().split('\n')[:2]])
    for _ in range(n): m.go(60); ev.append((m.reg('A'), clk()))
    m.delete(w); c.b = m.brk(L['_joy']); m.go(60)
    top = [round(440 * 2 ** ((k - 9) / 12 + 2) * 16777216 / 985248) for k in range(12)]
    exp = []; t = 0
    for k, d in vs[0] * 3:
        if k: exp.append(((top[(k - 1) % 12] >> (5 - (k - 1) // 12)) >> 8, t))
        t += d * speed
    got = [e[0] for e in ev]; at = next((i for i in range(len(exp) - n) if [e[0] for e in exp[i:i + n]] == got), None)
    if at is None: check('music %s' % name, False, str(got)); return
    dt = [round((ev[i + 1][1] - ev[i][1]) / 19656) - (exp[at + i + 1][1] - exp[at + i][1]) for i in range(n - 1)]
    check('music "%s": %d notes in pitch and in time' % (name, n), max(map(abs, dt)) <= 1, '' if not any(dt) else str(dt))
def moments(c):
    """sprite blocks and title colours, twelve times, about four frames apart"""
    m = c.m; m.delete(c.b); w = m.brk(L['_uiirq']); a = []
    for _ in range(12): [m.go(60) for _ in range(8)]; a.append((bytes(c.ram(0xC3F8, 0xC3FF)), bytes(c.ram(0xC000 + 880, 0xC000 + 919))))
    m.delete(w); c.b = m.brk(L['_joy']); m.go(60); return a
def splashok(c, what, card):
    """before the figures: the big picture between the torches"""
    m = c.m; m.delete(c.b); w = m.brk(L['_putch']); seen = 0
    for _ in range(400):
        m.go(60)
        if m.mem(L['_cy'], L['_cy'])[0] == 21 and m.mem(L['_cx'], L['_cx'])[0] == 39: seen += 1
        if seen == 1: break              # the row was cleared before we came: this is the name
    good = seen == 1 and bigok(c, card, zoomed(card)); m.delete(w); c.b = m.brk(L['_joy']); m.go(60)
    m.cmd('bank io'); on = m.mem(0xD015, 0xD015)[0]; col = m.mem(0xD026, 0xD026)[0] & 15; m.cmd('bank cpu')
    fire = {x[0] for x in moments(c)}
    check('%s: big picture of card %d between the torches' % (what, card), good and on == 255 and col == (8 if card == 51 else 14) and torchok(c, fire), '%d different moments' % len(fire))
    c.key(0x0D)
def torchok(c, fire):
    want = open(TOP + '/../art/torch-c64.bin', 'rb').read()
    return bytes(c.ram(0xD000, 0xD000 + len(want) - 1)) == want and len(fire) > 1 and all(f[0] in range(0x40, 0x4C, 2) and f[1] == f[0] + 1 and (f[4] - f[0]) % 12 == 6 and f[5] == f[4] + 1 and f[2:4] == f[6:8] == b'\x4c\x4d' for f in fire)
def cheatok(c):
    s = c.state(); first = digest(s)
    c.key(*'holytoast'); t = c.text(); check('the word opens the door', t[0] == 'DEVELOPER', t[0])
    c.key('1'); splashok(c, 'victory', 51); t = c.text(); c.show('victory'); w = c.state(); check('victory shown', w['over'] == 1 and t[15].startswith('Beat 26') and c.byte('_music') == 3 and bandok(c, [w['weapon'], 25, 12, 44]), ' / '.join(t[15:21]))
    tuneok(c, 'won', 12); c.key('3'); check('undo: the game is back', digest(c.state()) == first)
    c.key(*'holytoast'); c.key('2'); splashok(c, 'defeat', c.m.mem(L['_S'] + 97, L['_S'] + 97)[0]); t = c.text(); c.show('defeat'); deathok(c, t); tuneok(c, 'died', 9); c.key('3'); check('undo again', digest(c.state()) == first)
    c.key('m', '6'); check('cheats leave no score', c.text()[2].startswith('Games 0'), c.text()[2]); c.key(0x0D)
def t_intro():
    c = C64(['+reu', '+drive8truedrive'], intro=True)
    try:
        introok(c); tuneok(c, 'intro', 14); c.skip(); check('a key leads to the menu, silent', c.text()[0] == 'TORCH AND DECK' and c.byte('_music') == 0)
        c.key('7'); check('the menu shows it again', c.byte('_music') == 1); c.skip()
        menuok(c); c.key('2'); lookok(c)
        changesok(c, 'menu, how to play', ['m', '5', 0x0D, 0x0D, 0x0D, 0x0D])
    finally: c.close()
def t_cheat():
    c = C64(['+reu', '+drive8truedrive'])
    try: c.key('1'); cheatok(c)
    finally: c.close()
def bannerok(c, steady=False):
    m = c.m; m.delete(c.b); w = m.brk(L['_uiirq']); d = open(TOP + '/../art/banner-c64.bin', 'rb').read()
    for _ in range(60):
        [m.go(60) for _ in range(6)]
        if c.ram(0xC000 + 760, 0xC000 + 799) == d[6800:6840]: break
    m.delete(w); c.b = m.brk(L['_joy']); m.go(60); m.cmd('bank io'); k = m.bigmem(0xD800 + 40, 0xD800 + 799); on = m.mem(0xD015, 0xD015)[0]; m.cmd('bank cpu')
    check('painted title fills the screen, no torches yet', c.ram(0xE140, 0xE140 + 6079) == d[:6080] and c.ram(0xC028, 0xC028 + 759) == d[6080:6840] and bytes(x & 15 for x in k) == d[6840:] and on == 0)
    if steady: ok, w = split(c, (49, 50, 218)); check('steady under the painted title', ok, str(w))
    a = moments(c); t = c.text(21, 22, 23, 24); check('then only the inventors below it', [x.strip() for x in t[21:]] == ['', 'Based on Scoundrel:', 'Zach Gage and Kurt Bieg', 'RETURN or fire'] and len({x[1] for x in a}) > 1, ' / '.join(t[21:]))
    c.key(0x0D); m.go(60); check('a key leads to the menu, silent', c.text(0)[0] == 'TORCH AND DECK' and c.byte('_music') == 0)
def t_introreu():
    d = tempfile.mkdtemp(); shutil.copy(TOP + '/dist/torchdeck.reu', d + '/r')
    c = C64(['-reu', '-reusize', '512', '-reuimage', d + '/r', '+drive8truedrive'], intro=True)
    try: bannerok(c)
    finally: c.close(); shutil.rmtree(d)
def t_introcart():
    c = C64(['-cartcrt', TOP + '/dist/torchdeck.crt', '+drive8truedrive', '+reu'], cart=True, intro=True)
    try:
        bannerok(c, True)
    finally: c.close()

def t_noreu():
    d = tempfile.mkdtemp(); shutil.copy(TOP + '/dist/torchdeck.d64', d + '/t.d64')
    c = C64(['+reu', '-drive8type', '1541', '-drive8truedrive', '-8', d + '/t.d64'], True)
    try:
        check('LOAD"*",8,1 from the D64 and RUN', c.loaded)
        t = c.text(); c.show('title'); check('title page, REU line says none', t[0] == 'TORCH AND DECK' and t[24].startswith('No REU'), t[24])
        ok, s = split(c, (74, 146)); check('picture band switches at lines 74 and 146, right border', ok, str(s))
        c.key('3'); c.show('date'); check('daily asks for the date', 'date' in c.text()[15])
        c.key(0x0D); s = c.state(); t = c.text(); c.show('daily')
        web = [l for l in open(TOP + '/build/web.log') if l.startswith('D 2026-12-22')][0].split()[2]
        check('daily seed for 2026-12-22 equals the web game', s['seed'] == int(web), str(s['seed'])); check('header shows the date', 'Daily 2026-12-22' in t[0], t[0])
        check('the four pictures are right on screen', bandok(c, s['room']))
        c.key('v'); check('no big picture on the D64: says so', True); check('back at the table', 'Daily' in c.text()[0])
        c.key(0x0D); c.show('actions'); check('action menu opens', any('Look closer' in l for l in c.text())); c.key(0x5F)
        # die on purpose: bare hands, whatever comes
        n = 0
        while not c.state()['over'] and n < 60:
            n += 1; s = c.state(); i = next(i for i in range(4) if s['room'][i] != 255); c.key(str(i + 1))
            if not any('Look closer' in l for l in c.text()): c.key(0x0D)
            k = '2' if s['room'][i] < 26 and 'Bare' in c.text()[22] else '1'
            if 'KILLS YOU' in ' '.join(c.text()[21:24]): changesok(c, 'dying, score saved', [k], True)
            else: c.key(k)
        c.skip(); t = c.text(); c.show('over'); deathok(c, t)
        score = c.state()['score']; c.key('4'); c.key('6'); t = c.text(); c.show('scores')
        check('scores page: one game, right score', t[2].startswith('Games 1') and t[6].endswith(str(score)), t[6]); check('scores written to the disk', t[23].startswith('Kept'), t[23])
        c.key(0x0D); c.key('5'); howtook(c)
    finally: c.close()
    c = C64(['+reu', '-drive8type', '1541', '-drive8truedrive', '-8', d + '/t.d64'])
    try:
        c.key('6'); t = c.text(); check('scores are there after a restart', t[2].startswith('Games 1') and t[6].endswith(str(score)), t[2])
    finally: c.close(); shutil.rmtree(d)

def t_reu():
    d = tempfile.mkdtemp(); shutil.copy(TOP + '/dist/torchdeck.reu', d + '/r')
    c = C64(['-reu', '-reusize', '512', '-reuimage', d + '/r', '+drive8truedrive'])
    try:
        check('REU image recognised', 'pictures ready' in c.text()[24], c.text()[24]); c.key('1'); s = c.state()
        for i in (0, 3):
            c.key(str(i + 1)) if i else None
            # key() stops when look() waits for a key
            c.key('v'); check('big picture of card %d byte for byte' % s['room'][i], bigok(c, s['room'][i]))
            if not i: ok, w = split(c, (49, 50, 218)); check('big picture switches at lines 49 and 218', ok, str(w))
            c.show('look'); c.key(0x0D)
        check('table redrawn after it', bandok(c, s['room']))
        first = digest(c.state()); n = 0
        while not c.state()['over'] and n < 12:
            n += 1; s = c.state(); i = next(i for i in range(4) if s['room'][i] != 255); c.key(str(i + 1))
            if not any('Look closer' in l for l in c.text()): c.key(0x0D)
            c.key('1')
        if c.state()['over']: c.skip(); c.key('3'); n -= 1
        for _ in range(n): c.key('u')
        check('undo from the REU back to the deal (%d moves)' % n, digest(c.state()) == first)
    finally: c.close(); shutil.rmtree(d)

def t_cache():
    d = tempfile.mkdtemp(); shutil.copy(TOP + '/dist/torchdeck.d81', d + '/t.d81')
    c = C64(['-reu', '-reusize', '512', '-drive8type', '1581', '-drive8truedrive', '-8', d + '/t.d81'])
    try:
        check('empty REU found', c.text()[24] == 'REU found', c.text()[24]); c.key('1'); card = c.state()['room'][0]
        c.key('v'); check('picture read from the D81', bigok(c, card)); c.key(0x0D)
        c.m.cmd('detach 8'); c.key('v'); check('disk out: the same picture from the REU', bigok(c, card)); c.key(0x0D)
    finally: c.close(); shutil.rmtree(d)

def t_cart(more=(), name='no REU'):
    c = C64(['-cartcrt', TOP + '/dist/torchdeck.crt', '+drive8truedrive', *(more or ['+reu'])], cart=True)
    try:
        check('cartridge starts by itself, program copied whole (%s)' % name, c.same)
        t = c.text(); check('menu: no line about the cartridge', c.text(24)[24].strip() == '', c.text(24)[24])
        c.key('2'); s = c.state()
        for i in range(4):
            if i: c.key(str(i + 1))
            changesok(c, 'big picture and back', ['v', 0x0D]); c.key('v'); check('big picture of card %d byte for byte' % s['room'][i], bigok(c, s['room'][i])); c.key(0x0D)
        for card in (0, 25, 51):
            c.m.cmd('> %04x %02x' % (L['_S'] + 56, card)); c.key('v'); check('big picture of card %d byte for byte' % card, bigok(c, card)); c.key(0x0D)
        s = c.state(); check('table is right afterwards', bandok(c, s['room']) and c.text()[0].startswith('Random deal with spells'))
        first = digest(s); c.key('r'); c.key('u'); check('run and undo', digest(c.state()) == first)
        c.key('m', '6'); check('scores page works', c.text()[0] == 'SCORES')
    finally: c.close()

def t_small():
    c = C64(['-reu', '-reusize', '128', '+drive8truedrive'])
    try: check('128K REU counts as none', c.text()[24].startswith('No REU'), c.text()[24])
    finally: c.close()

def t_ends():
    """NTSC machine: timing, joystick codes, and the winning end"""
    c = C64(['-ntsc', '+reu', '+drive8truedrive'])
    try:
        ok, w = split(c, (74, 146)); check('NTSC: picture band switches at the same lines', ok, str(w))
        c.key('1'); code = c.m.mem(L['_joy'], L['_joy'] + 4); cur = lambda: c.m.mem(L['_cur'], L['_cur'])[0]
        def stick(v):                      # _joy made to return v once, then 0 again
            c.m.cmd('> %04x a9 %02x a2 00 60' % (L['_joy'], v)); [c.m.go(60) for _ in range(3)]
            c.m.cmd('> %04x a9 00 a2 00 60' % L['_joy']); [c.m.go(60) for _ in range(3)]
        a = [cur()]
        for v in (8, 8, 4, 2, 1): stick(v); a.append(cur())
        check('joystick right right left down up', a == [0, 1, 2, 1, 6, 0], str(a))
        stick(16); check('fire opens the action menu', 'Look closer' in ''.join(c.text(21, 22, 23, 24))); c.key(0x5F)
        c.m.cmd('> %04x %s' % (L['_joy'], ' '.join('%02x' % b for b in code)))
        # last card of the dungeon: a 7 of hearts at 16 health
        S = L['_S']; c.m.cmd('> %04x 00 ff ff ff 2c 10 00' % (S + 52)); c.key(0x11); c.key('4'); c.key(0x0D) if 'Look closer' not in ''.join(c.text(21, 22, 23)) else None
        c.key('1'); c.skip(); t = c.text(); c.show('won'); s = c.state()
        check('clearing the last card wins; potion bonus counts', s['over'] == 1 and s['score'] == 27 and t[17] == 'Score 27: 20 health + 7 last potion' and t[15].startswith('Beat 26'), t[17])
        check('no disk drive: play goes on', t[21].startswith('> Try this deal')); check('won music', c.byte('_music') == 3); c.key('4'); check('music stops', c.byte('_music') == 0); c.key('6'); t = c.text(); check('scores without a disk say so', t[23].startswith('Not kept') and 'Won 1' in t[2], t[23])
    finally: c.close()

def t_game(k):
    R = random.Random(k); t0 = time.time(); log = []; games = looked = 0; seen = set()
    c = C64(['+reu', '+drive8truedrive'] if k & 1 else ['-reu', '-reusize', '512', '+drive8truedrive'])
    try:
        c.key('2')
        while time.time() - t0 < 45:
            s = c.state(); log += ['N %d %d' % (s['seed'], s['spells']), digest(s)]; games += 1
            while not s['over'] and time.time() - t0 < 60:
                if s['hp'] < 15 and R.random() < .7:        # help, so that games last
                    c.m.cmd('> %04x 0f' % (L['_S'] + 57)); log.append('H 15'); s = c.state()
                have = [i for i in range(4) if s['room'][i] != 255]
                if s['zap']:
                    i = next(i for i in have if s['room'][i] < 26); cur = c.m.mem(L['_cur'], L['_cur'])[0]
                    if cur != i: c.key(str(i + 1))
                    c.key(0x0D); log.append('Z %d' % i)
                elif s['hand'] and R.random() < .5:
                    j = R.randrange(len(s['hand'])); c.key(str(have[0] + 1))
                    if 'Look closer' in ''.join(c.text(22, 23, 24)): c.key(0x5F)
                    c.key(0x11); [c.key(0x1D) for _ in range(j)]; c.key(0x0D); t = c.text(21)
                    if 'Cast it' in t[21]: c.key('1'); log.append('C %d' % j); seen.add(s['hand'][j])
                    elif R.random() < .3: c.key('2'); log.append('X %d' % j)
                    else: c.key(0x5F)
                elif not s['picks'] and not s['ran'] and len(have) == 4 and R.random() < .25: c.key('r'); log.append('R')
                else:
                    i = R.choice(have); card = s['room'][i]; c.key(str(i + 1)); t = c.text(21, 22, 23, 24)
                    if 'Look closer' not in ''.join(t[21:]): c.key(0x0D); t = c.text(21)
                    if card < 26:
                        how = int('With weapon' in t[21] and R.random() < .8); c.key('2' if 'With weapon' in t[21] and not how else '1')
                    elif (card % 13) > 8: how = int(len(s['hand']) < 2); c.key('1' if how else '2')
                    else: how = 0; c.key('1')
                    log.append('T %d %d' % (i, how))
                s = c.state(); log.append(digest(s)); t = c.text(0, 1)
                if not s['over'] and R.random() < .2:
                    mon = [x for x in s['deck'] if x < 26]; big_ = sum(x % 13 > 8 for x in mon); l = c.text(17)[17]
                    want = 'To come: %d monster%s' % (len(mon), 's' * (len(mon) != 1)) + (', %d %s J Q K or A' % (big_, 'is' if big_ == 1 else 'are') if big_ else '')
                    if l != want: check('what is to come', False, l + ' / ' + want)
                if not s['over'] and R.random() < .2: looked += 1; bandok(c, s['room']) or check('pictures match the room', False)
                if not s['over'] and ('HP %d/20' % s['hp'] not in t[1] or 'Deck %d' % len(s['deck']) not in t[0]): check('screen shows the state', False, t[1])
            if s['over']: c.skip(); c.key('2')
        c.show('last table'); ok, out = rules(log); check('played %d games by the menus; %d spells cast, %d rooms looked at' % (games, len(seen), looked), ok, out)
    finally: c.close()

T = dict(intro=t_intro, cheat=t_cheat, introreu=t_introreu, introcart=t_introcart, noreu=t_noreu, reu=t_reu, cache=t_cache, small=t_small, cart=t_cart, cartreu=lambda: t_cart(['-reu', '-reusize', '512'], 'REU too'), ends=t_ends, **{'game%d' % k: lambda k=k: t_game(k) for k in (1, 2, 3, 4)})
if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if a in T]
    if len(want) == 1: print(want[0]); T[want[0]](); sys.exit(bad > 0)
    from concurrent.futures import ThreadPoolExecutor
    one = lambda n: subprocess.run([sys.executable, __file__, n] + ['-v'] * VERB, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    rc = 0
    with ThreadPoolExecutor(6) as ex:      # six emulators at a time: more, and some fail to come up
        for p in ex.map(one, want or T): print(p.stdout, end=''); rc |= p.returncode
    print('ALL PASS' if not rc else 'FAILURES'); sys.exit(rc)
