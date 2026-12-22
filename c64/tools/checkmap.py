import os, re, sys
m = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../build/map.txt')).read()
seg = {a: (int(b, 16), int(c, 16)) for a, b, c in re.findall(r'^(\w+)\s+([0-9A-F]{6})\s+([0-9A-F]{6})\s+[0-9A-F]{6}\s+\d+$', m, re.M)}
end = max(e for n, (s, e) in seg.items() if n != 'COLD'); print('program ends at $%04X (limit $BFFF)' % end, 'BSS $%04X-$%04X' % seg['BSS'])
lab = {b: int(a, 16) for a, b in re.findall(r'al 00([0-9A-F]{4}) \.(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../build/labels.txt')).read())}
if seg['BSS'][0] < 0xA000 or lab['_cartread'] > 0x7F00: sys.exit('cartridge: code or buffers under the ROM window $8000-$9FFF')
if end > 0xBFFF: sys.exit('too big: runs into the screen at $C000')
