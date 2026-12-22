#!/usr/bin/env python3
"""Build the standalone web app (web/) from index.html, the
artifact source. Run after every change to index.html:
    python3 tools/build_web.py          web/, for tools/server.py
    python3 tools/build_web.py pages    pages/, for GitHub Pages: no server,
                                        scores stay in the browser
"""
import os, shutil, sys
PAGES = sys.argv[1:] == ['pages']
URL = 'https://mlongval.github.io/torch-and-deck/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'index.html')).read()
head = '''<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Torch &amp; deck">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="theme-color" content="#0f1e22">
<link rel="icon" type="image/png" sizes="32x32" href="icon-32.png">
<link rel="apple-touch-icon" href="icon-180.png">
<link rel="manifest" href="manifest.webmanifest">
'''
if PAGES: head += f'''<meta property="og:title" content="Torch and deck">
<meta property="og:description" content="A solo dungeon crawl with a deck of cards, based on Scoundrel by Zach Gage and Kurt Bieg.">
<meta property="og:type" content="website">
<meta property="og:url" content="{URL}">
<meta property="og:image" content="{URL}icon-512.png">
'''
def rep(a, b):
    global src
    if src.count(a) != 1: sys.exit('build_web: cannot find ' + a[:60])
    src = src.replace(a, b)
rep('<title>Torch and deck</title>\n', '<title>Torch and deck</title>\n' + head)
if not PAGES:
  shim = open(os.path.join(ROOT, 'tools', 'shim.js')).read()
  i = src.rindex('<script>')
  src = src[:i] + '<script>\n' + shim + '</script>\n' + src[i:]
  rep("'Shared across your devices where you are signed in to claude.ai.'", "'Shared across your devices through your own server.'")
  rep("'Saved on this device only.'", "'Saved on this device only (the server could not be reached).'")
web = os.path.join(ROOT, 'pages' if PAGES else 'web')
os.makedirs(web, exist_ok=True)
open(os.path.join(web, 'index.html'), 'w').write(src)
art = os.path.join(web, 'art')
os.makedirs(art, exist_ok=True)
for f in os.listdir(os.path.join(ROOT, 'art')):
    if f.endswith(('.webp', '.js')): shutil.copy2(os.path.join(ROOT, 'art', f), art)
for f in os.listdir(os.path.join(ROOT, 'launcher')):
    if f.startswith('icon-') or f.endswith('.webmanifest'): shutil.copy2(os.path.join(ROOT, 'launcher', f), web)
print('built', web)
