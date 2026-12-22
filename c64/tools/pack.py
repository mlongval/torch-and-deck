#!/usr/bin/env python3
"""LZ for the card pictures (unpacked by _unlz in src/hw.s, which stops
at the 810th byte).  Bits come from bytes read as they are needed.
A picture is first put in column order, cell by cell.
  0 + gamma(n) + n bytes      literals
  1 + 0 + gamma(n-1)          copy n (2..) from the last distance
  1 + 1 + gamma(h+1) + byte + gamma(n-1)   distance h*256 + byte + 1"""
import os
from concurrent.futures import ProcessPoolExecutor
N = 810
def eg(n): return 2 * n.bit_length() - 1
def turn(p):                               # rows of 72 bytes -> cells down each column
    f = lambda q: bytes(q[r * 9 + c] for c in range(9) for r in range(9))
    return b''.join(p[(r * 9 + c) * 8:(r * 9 + c) * 8 + 8] for c in range(9) for r in range(9)) + f(p[648:729]) + f(p[729:810])
def parse(d):
    n = len(d); INF = 1 << 30              # forward; a few best last distances kept per position
    st = [dict() for _ in range(n + 1)]; st[0][1] = (0, None)
    for i in range(n):
        best = sorted(st[i].items(), key=lambda kv: kv[1][0])[:6]
        if not best: continue
        def put(j, off, cost, step):
            o = st[j].get(off)
            if o is None or cost < o[0]: st[j][off] = (cost, step)
        ml = {}
        for off in range(1, i + 1):
            if d[i] != d[i - off]: continue
            L = 1
            while i + L < n and L < 255 and d[i + L] == d[i + L - off]: L += 1
            if L > 1: ml[off] = L
        lens = {}
        for off, L in ml.items():          # nearest distance class for each length
            c = eg((off - 1) // 256 + 1)
            for l in range(2, L + 1):
                if l not in lens or c < lens[l][0]: lens[l] = (c, off)
        for lo, (c, _) in best:
            for L in range(1, min(48, n - i) + 1): put(i + L, lo, c + 1 + eg(L) + 8 * L, (i, lo, 'L', L))
            for l in range(2, ml.get(lo, 0) + 1): put(i + l, lo, c + 2 + eg(l - 1), (i, lo, 'R', l))
        lo, (c, _) = best[0]
        for l, (k, off) in lens.items(): put(i + l, off, c + 2 + k + 8 + eg(l - 1), (i, lo, 'M', l))
        if i > 200: st[i - 200] = {k: v for k, v in st[i - 200].items()}
    off = min(st[n], key=lambda k: st[n][k][0]); out = []; j = n
    while j:
        s = st[j][off][1]; out.append((s[2], s[3], off)); j, off = s[0], s[1]
    return out[::-1]
def pack(d):
    out = bytearray(); bp = [-1, 0]
    def bit(b):
        if not bp[1]: out.append(0); bp[0] = len(out) - 1; bp[1] = 8
        bp[1] -= 1; out[bp[0]] |= b << bp[1]
    def gamma(v):                          # value bits each announced by a 1, from the top; 0 ends
        for k in range(v.bit_length() - 2, -1, -1): bit(1); bit(v >> k & 1)
        bit(0)
    i = 0
    for t, L, off in parse(d):
        if t == 'L': bit(0); gamma(L); out += d[i:i + L]
        else:
            bit(1); bit(t == 'M')
            if t == 'M': gamma((off - 1 >> 8) + 1); out.append(off - 1 & 255)
            gamma(L - 1)
        i += L
    return bytes(out)
def unpack(p):
    o = bytearray(); s = [0, 0, 0]
    def byte(): s[0] += 1; return p[s[0] - 1]
    def bit():
        if not s[1]: s[2] = byte(); s[1] = 8
        s[1] -= 1; return s[2] >> s[1] & 1
    def gamma():
        v = 1
        while bit(): v = v * 2 + bit()
        return v
    off = 1
    while len(o) < N:
        if not bit():
            for _ in range(gamma()): o.append(byte())
        else:
            if bit(): h = gamma() - 1; off = h * 256 + byte() + 1
            for _ in range(gamma() + 1): o.append(o[-off])
    return bytes(o)
def one(p): q = pack(p); assert unpack(q) == p; return q
if __name__ == '__main__':
    B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
    d = open(B + '/bare.bin', 'rb').read()
    with ProcessPoolExecutor(6) as e: ps = list(e.map(one, [turn(d[i:i + N]) for i in range(0, len(d), N)]))
    off = 104; t = bytearray()             # a table of 52 offsets, then the pictures
    for p in ps: t += off.to_bytes(2, 'little'); off += len(p)
    open(B + '/art.bin', 'wb').write(bytes(t) + b''.join(ps))
    print('art.bin', off, 'of', len(d))
