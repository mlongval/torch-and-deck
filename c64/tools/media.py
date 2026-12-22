#!/usr/bin/env python3
"""build/big.bin -> dist/: TORCHDECK.REU, .D64 (game), .D81 (game + big pictures)"""
import os, subprocess
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = R + '/build'; D = R + '/dist'
C1541 = os.path.expanduser(os.environ.get('C1541', '~/opt/vicii-kawari/bin/c1541'))
os.makedirs(D, exist_ok=True)
big = open(B + '/big.bin', 'rb').read(); n = 4410; assert len(big) == 52 * n
r = bytearray(512 * 1024)
r[0:16] = b'TORCHDECK REU 01'; r[0x100:0x134] = b'\xa5' * 52
for i in range(52): a = i // 14 * 65536 + 0x400 + i % 14 * 4608; r[a:a + n] = big[i * n:i * n + n]
ban = open(R + '/../art/banner-c64.bin', 'rb').read() + b'TB'; r[4 * 65536:4 * 65536 + len(ban)] = ban      # bank 4: the title banner
open(D + '/torchdeck.reu', 'wb').write(r)
prg = open(B + '/torchdeck.prg', 'rb').read(); open(D + '/torchdeck.prg', 'wb').write(prg)
args = []
for i in range(52):
    open(B + '/p%02d' % i, 'wb').write(big[i * n:i * n + n]); args += ['-write', B + '/p%02d' % i, 'p%02d,s' % i]
for kind in ('d64', 'd81'):
    f = D + '/torchdeck.' + kind
    if os.path.exists(f): os.remove(f)
    subprocess.run([C1541, '-format', 'torch and deck,td', kind, f, '-write', D + '/torchdeck.prg', 'torchdeck'] + (args if kind == 'd81' else []), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print({f: os.path.getsize(D + '/' + f) for f in sorted(os.listdir(D))})
