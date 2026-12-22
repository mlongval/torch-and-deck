#!/usr/bin/env python3
"""dist/torch-and-deck-c64-VERSION.zip: everything to play, to pass on"""
import os, sys, zipfile
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); N = 'torch-and-deck-c64-' + sys.argv[1]
with zipfile.ZipFile(C + '/dist/' + N + '.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for e in ('crt', 'd64', 'd81', 'reu', 'prg'): z.write(C + '/dist/torchdeck.' + e, N + '/torchdeck.' + e)
    z.write(C + '/PLAYING.txt', N + '/README.txt'); z.write(C + '/../LICENSE', N + '/LICENSE.txt')
