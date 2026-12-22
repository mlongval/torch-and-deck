#!/usr/bin/env python3
"""Torch and deck as a plain web app.

Serves web/ (built by tools/build_web.py) and a tiny history
store for syncing finished games between devices:
  GET    /api/games        -> list of game records
  PUT    /api/games/<id>   -> store one record (JSON object)
  DELETE /api/games/<id>
Records live in data/games.json. One player, so no accounts:
keep it on a private network.
"""
import argparse, json, os, re, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, 'web')
STORE = os.path.join(ROOT, 'data', 'games.json')
LOCK = threading.Lock()
ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')

def load():
    try:
        with open(STORE) as f: return json.load(f)
    except (OSError, ValueError): return {}

def save(d):
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    tmp = STORE + '.tmp'
    with open(tmp, 'w') as f: json.dump(d, f)
    os.replace(tmp, STORE)

class H(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      '.webmanifest': 'application/manifest+json', '.webp': 'image/webp',
                      '.js': 'text/javascript'}
    def __init__(self, *a, **k): super().__init__(*a, directory=WEB, **k)
    def log_message(self, *a): pass
    def end_headers(self):
        if self.path in ('/', '/index.html') or self.path.startswith('/api/'):
            self.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    def reply(self, code, obj=None):
        b = json.dumps(obj).encode() if obj is not None else b''
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def gid(self):
        m = re.match(r'^/api/games/([^/?]+)$', self.path)
        return m and ID.match(m.group(1)) and m.group(1)
    def do_GET(self):
        if self.path == '/healthz': return self.reply(200, 'ok')
        if self.path.split('?')[0] == '/api/games':
            with LOCK: return self.reply(200, list(load().values()))
        return super().do_GET()
    def do_PUT(self):
        i = self.gid()
        n = int(self.headers.get('Content-Length') or 0)
        if not i or not 0 < n <= 4096: return self.reply(400, 'bad request')
        try: rec = json.loads(self.rfile.read(n))
        except ValueError: return self.reply(400, 'bad json')
        if not isinstance(rec, dict): return self.reply(400, 'not an object')
        with LOCK:
            d = load(); d[i] = rec
            if len(d) > 20000: return self.reply(507, 'full')
            save(d)
        self.reply(200, 'ok')
    def do_DELETE(self):
        i = self.gid()
        if not i: return self.reply(400, 'bad request')
        with LOCK:
            d = load(); d.pop(i, None); save(d)
        self.reply(200, 'ok')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--host', default='127.0.0.1'); p.add_argument('--port', type=int, default=18630)
    a = p.parse_args()
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()
