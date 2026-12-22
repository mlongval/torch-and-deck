#!/usr/bin/env python3
"""build/main.prg + build/cold.bin -> build/torchdeck.prg: the texts
follow at $C000, from where the program moves them to $D000."""
import os
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
m = open(B + '/main.prg', 'rb').read(); c = open(B + '/cold.bin', 'rb').read()
assert m[:2] == b'\x01\x08' and len(m) - 2 <= 0xC000 - 0x801 and len(c) <= 4096
open(B + '/torchdeck.prg', 'wb').write(m.ljust(0xC000 - 0x801 + 2, b'\0') + c)
print('texts under the I/O: %d of 4096' % len(c))
