"""Local read-only viewer for the Grounded MUIE dataset. Python 3.8+, standard library only.

    python server.py [--data DIR] [--port 8765] [--no-open]

DIR is the dataset folder that holds annotations/ and the media archives (zipped or unzipped).
By default it is the parent of this folder.
"""
import argparse, collections, gzip, json, mimetypes, os, struct, sys, threading, time, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache', 'index.json.gz')
SPLITS = ('test', 'train')
ZIPS = {'images': 'images.zip', 'audio': 'audio.zip', 'video_frames': 'video_frames.zip'}
MULTI = ('ent', 'rel', 'evt')
FACETS = ('split', 'cell', 'align', 'src', 'ref') + MULTI


def public(d):
    """The fields the page shows."""
    out = {k: d[k] for k in ('id', 'split', 'cell', 'task', 'modalities', 'alignment', 'text', 'image', 'video',
                             'entities', 'relations', 'events', 'instruction', 'output')}
    out['source'] = d['source']['dataset']
    out['audio'] = d['audio'] and {k: d['audio'][k] for k in ('path', 'dur', 'transcript')}
    out['qa'] = {k: d['qa'][k] for k in ('question', 'options', 'answer', 'target', 'ref_modality')}
    return out


def index_row(d, off, size):
    text, tr = d['text'] or '', (d['audio'] or {}).get('transcript') or ''
    names = [e['name'] for e in d['entities']]
    return {
        'id': d['id'], 'split': d['split'], 'cell': d['cell'], 'align': d['alignment'],
        'src': d['source']['dataset'], 'ref': d['qa']['ref_modality'],
        'ent': sorted({e['type'] for e in d['entities']}),
        'rel': sorted({r['relation'] for r in d['relations']}),
        'evt': sorted({e['type'] for e in d['events']}),
        'n': [len(d['entities']), len(d['relations']), len(d['events'])],
        'pre': (text or tr or ', '.join(names))[:140],
        's': '\n'.join([d['id'], text, tr, *names, d['qa']['question']]).lower(),
        'at': [off, size],
    }


def load_index(data):
    paths = [os.path.join(data, 'annotations', s + '.jsonl') for s in SPLITS]
    stamp = [[os.path.getsize(p), int(os.path.getmtime(p))] for p in paths]
    if os.path.exists(CACHE):
        try:
            with gzip.open(CACHE, 'rt', encoding='utf-8') as f:
                c = json.load(f)
            if c['stamp'] == stamp:
                return c['rows']
        except (OSError, ValueError, KeyError, EOFError):
            pass
    rows = []
    print('First run: building the index (cached afterwards)...', flush=True)
    for p in paths:
        off = 0
        with open(p, 'rb') as f:
            for line in f:
                rows.append(index_row(json.loads(line), off, len(line)))
                off += len(line)
                if len(rows) % 5000 == 0:
                    print(f'  {len(rows)} instances', flush=True)
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with gzip.open(CACHE + '.tmp', 'wt', encoding='utf-8', compresslevel=3) as f:
            json.dump({'stamp': stamp, 'rows': rows}, f, ensure_ascii=False)
        os.replace(CACHE + '.tmp', CACHE)
    except OSError as e:
        print(f'  index not cached: {e}')
    return rows


class Store:
    def __init__(self, data):
        self.data = data
        self.rows = load_index(data)
        self.by_id = {r['id']: i for i, r in enumerate(self.rows)}
        self.media = {}
        for top, z in ZIPS.items():
            path = os.path.join(data, z)
            if not os.path.exists(path):
                if not os.path.isdir(os.path.join(data, top)):
                    print(f'Warning: neither {z} nor {top}/ found; that media will not show.')
                continue
            with zipfile.ZipFile(path) as f:
                for i in f.infolist():
                    if i.compress_type == zipfile.ZIP_STORED and not i.is_dir():
                        self.media[f'{top}/{i.filename}'] = (path, i.header_offset, i.file_size)

    def item(self, i):
        r = self.rows[i]
        with open(os.path.join(self.data, 'annotations', r['split'] + '.jsonl'), 'rb') as f:
            f.seek(r['at'][0])
            return public(json.loads(f.read(r['at'][1])))

    def query(self, flt, q):
        flt = {k: set(v) for k, v in flt.items() if k in FACETS and v}
        words = q.lower().split()
        counts = {k: collections.Counter() for k in FACETS}
        hits = []
        for i, r in enumerate(self.rows):
            if words and not all(w in r['s'] for w in words):
                continue
            miss = None
            for k, want in flt.items():
                if not (want.intersection(r[k]) if k in MULTI else r[k] in want):
                    if miss:
                        break
                    miss = k
            else:
                # A facet's own counts ignore its own selection, so alternatives stay visible.
                for k in ((miss,) if miss else FACETS):
                    counts[k].update(r[k] if k in MULTI else (r[k],))
                if not miss:
                    hits.append(i)
        return {'total': len(self.rows), 'hits': hits, 'facets': {k: c.most_common() for k, c in counts.items()}}

    def brief(self, ids):
        keep = ('id', 'split', 'cell', 'src', 'align', 'n', 'pre')
        return [{'i': i, **{k: self.rows[i][k] for k in keep}} for i in ids if 0 <= i < len(self.rows)]


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    store = None

    def log_message(self, *a):
        pass

    def reply(self, body, ctype='application/json; charset=utf-8', code=200, headers=()):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        a = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == '/':
                with open(os.path.join(HERE, 'index.html'), 'rb') as f:
                    self.reply(f.read(), 'text/html; charset=utf-8', headers=[('Cache-Control', 'no-store')])
            elif u.path == '/api/query':
                self.reply(self.store.query(json.loads(a.get('f', '{}')), a.get('q', '')))
            elif u.path == '/api/rows':
                self.reply(self.store.brief([int(x) for x in a.get('i', '').split(',') if x]))
            elif u.path == '/api/item':
                self.reply(self.store.item(int(a['i'])))
            elif u.path == '/api/find':
                self.reply({'i': self.store.by_id.get(a.get('id', ''))})
            elif u.path.startswith('/media/'):
                self.send_media(unquote(u.path[7:]))
            else:
                self.reply({'error': 'not found'}, code=404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (KeyError, IndexError, ValueError) as e:
            self.reply({'error': repr(e)}, code=400)
        except OSError as e:
            self.reply({'error': f'Could not read the dataset: {e.strerror}'}, code=503)

    def send_media(self, name):
        hit = self.store.media.get(name)
        if hit:
            path, head, size = hit
        else:
            root = os.path.realpath(self.store.data)
            path, head = os.path.realpath(os.path.join(root, name)), None
            tops = tuple(os.path.join(root, t) + os.sep for t in ZIPS)
            if not path.startswith(tops) or not os.path.isfile(path):
                return self.reply({'error': 'no such file'}, code=404)
            size = os.path.getsize(path)
        lo, hi, code = 0, size - 1, 200
        rng = self.headers.get('Range', '')
        if rng.startswith('bytes=') and ',' not in rng:
            s, e = rng[6:].split('-', 1)
            lo, hi = (int(s), min(int(e), size - 1) if e else size - 1) if s else (max(0, size - int(e)), size - 1)
            code = 206
            if lo > hi:
                return self.reply(b'', code=416, headers=[('Content-Range', f'bytes */{size}')])
        with open(path, 'rb') as f:
            start = 0
            if head is not None:
                f.seek(head + 26)
                n, x = struct.unpack('<HH', f.read(4))
                start = head + 30 + n + x
            f.seek(start + lo)
            body = f.read(hi - lo + 1)
        h = [('Accept-Ranges', 'bytes'), ('Cache-Control', 'max-age=3600')]
        if code == 206:
            h.append(('Content-Range', f'bytes {lo}-{hi}/{size}'))
        ctype = 'audio/flac' if name.endswith('.flac') else mimetypes.guess_type(name)[0] or 'application/octet-stream'
        self.reply(body, ctype, code, h)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data', default=os.path.dirname(HERE))
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--no-open', action='store_true')
    a = p.parse_args()
    url = f'http://127.0.0.1:{a.port}/'
    if not all(os.path.isfile(os.path.join(a.data, 'annotations', s + '.jsonl')) for s in SPLITS):
        sys.exit(f'No annotations/test.jsonl and annotations/train.jsonl in {a.data}. Use --data to point to the dataset folder.')
    try:
        srv = ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    except OSError:
        sys.exit(f'Port {a.port} is in use. Try --port {a.port + 1}.')
    t = time.time()
    try:
        Handler.store = Store(a.data)
    except PermissionError as e:
        sys.exit(f'No permission to read the dataset: {e}')
    print(f'Ready: {len(Handler.store.rows)} instances in {time.time() - t:.1f} s')
    print(f'Open {url} (Ctrl+C to stop)', flush=True)
    if not a.no_open:
        threading.Timer(0.3, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
