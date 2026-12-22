#!/usr/bin/env python3
"""dist/torchdeck.crt (and .bin): 512K Magic Desk cartridge.
bank 0 start-up, 1-7 the program, 8-59 one big picture each, 60 the banner."""
import os, subprocess
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = R + '/build'; D = R + '/dist'
CC = os.path.expanduser(os.environ.get('CC65', '~/opt/cc65/bin')) + '/'
prg = open(B + '/torchdeck.prg', 'rb').read(); assert prg[:2] == b'\x01\x08'; prg = prg[2:]
n = -(-len(prg) // 8192); assert n <= 7 and 0x801 + len(prg) <= 0xD001
open(B + '/cart.cfg', 'w').write('MEMORY { M: start = $8000, size = $2000, file = %O, fill = yes, fillval = $FF; }\nSEGMENTS { CODE: load = M, type = ro; }\n')
subprocess.run([CC + 'ca65', '-D', 'PRGBANKS=%d' % n, '-o', B + '/cart.o', R + '/src/cart.s'], check=True)
subprocess.run([CC + 'ld65', '-C', B + '/cart.cfg', '-o', B + '/cart0.bin', B + '/cart.o'], check=True)
rom = bytearray(b'\xff' * (64 * 8192)); rom[:8192] = open(B + '/cart0.bin', 'rb').read(); rom[8192:8192 + len(prg)] = prg
big = open(B + '/big.bin', 'rb').read()
for i in range(52): a = (8 + i) * 8192; rom[a:a + 4410] = big[i * 4410:i * 4410 + 4410]
ban = open(R + '/../art/banner-c64.bin', 'rb').read() + b'TB'; rom[60 * 8192:60 * 8192 + len(ban)] = ban      # bank 60: the title banner
crt = b'C64 CARTRIDGE   ' + (64).to_bytes(4, 'big') + b'\x01\x00' + (19).to_bytes(2, 'big') + b'\x00\x01' + bytes(6) + b'TORCH AND DECK'.ljust(32, b'\0')
for k in range(64):
    crt += b'CHIP' + (0x2010).to_bytes(4, 'big') + (0).to_bytes(2, 'big') + k.to_bytes(2, 'big') + (0x8000).to_bytes(2, 'big') + (0x2000).to_bytes(2, 'big') + rom[k * 8192:k * 8192 + 8192]
open(D + '/torchdeck.crt', 'wb').write(crt); open(D + '/torchdeck.bin', 'wb').write(rom)
print('cartridge: program in %d banks, %d bytes' % (n, len(crt)))
