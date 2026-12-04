"""RDB4 coverage eval: barcodes from a labelled set of photos, then look-ups in the sources measurable at $0.

Nothing here spends money, holds a key or writes to a database. Private data (photos, the labels, the answers) is read
from and written to the folders you pass; none of it belongs in the repo.

  python rdb4.py decode  --photos DIR --out DIR --zxing DIR [--only SUBSTR]
  python rdb4.py lookup  --labels labels.json --out DIR [--sources upcitemdb,openlibrary,wikidata,opf,musicbrainz]
  python rdb4.py tmdbmatch --refs refs.txt --out DIR   (one tmdb_movie:ID or tmdb_tv:ID a line; asks Wikidata P4947/P4983)
  python rdb4.py coverage --results results.json       (per-source and union coverage by kind, from your hand judgments)
  python rdb4.py tokens  --texts texts.json          (needs tiktoken; counts cl100k_base tokens per text)

decode:  needs Pillow and pillow-heif (HEIC) and Node with zxing-wasm. Every photo is tried at full size, 1600 and 1000
         pixels (as the app's scanner does); retail codes only (EAN-13, UPC-A, EAN-8, UPC-E); check digit must pass.
lookup:  every distinct barcode in labels.json against each source, once: answers are cached under OUT/cache/.
         UPCitemdb waits a minute after a 429 (burst limit) and stops at a second one in a row; the rest are recorded "not measured".
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
UA = 'provenance-coverage-eval/0.1'
SCALES = [None, 1600, 1000]  # None = as stored (rotated upright by its EXIF)


# ---- barcodes (the same rules as backend/app/gtin.py) -------------------------------------------------------------
def _mod10(body):
    return (10 - sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body))) % 10) % 10


def upce_to_upca(u):
    ns, d, chk = u[0], u[1:7], u[7]
    last = d[5]
    if last in '012':
        body = d[0:2] + last + '0000' + d[2:5]
    elif last == '3':
        body = d[0:3] + '00000' + d[3:5]
    elif last == '4':
        body = d[0:4] + '00000' + d[4]
    else:
        body = d[0:5] + '0000' + last
    return ns + body + chk


def kind_of(d):
    n = len(d)
    if not d.isdigit():
        return None
    if n == 12:
        return 'UPC-A'
    if n == 13:
        return 'ISBN-13' if d[:3] in ('978', '979') else 'EAN-13'
    if n == 8:
        return 'UPC-E' if d[0] in '01' else 'EAN-8'
    return None


def canonical(d):
    """The check digit must pass; UPC-E expands, UPC-A pads to EAN-13. Returns (canonical, kind) or None."""
    k = kind_of(d)
    if k is None:
        return None
    x = upce_to_upca(d) if k == 'UPC-E' else d
    if _mod10(x[:-1]) != int(x[-1]):
        return None
    if len(x) == 12:
        x = '0' + x
    return x, k


def isbn10(isbn13):
    if not isbn13.startswith('978'):
        return None
    body = isbn13[3:12]
    s = sum((10 - i) * int(c) for i, c in enumerate(body)) % 11
    c = (11 - s) % 11
    return body + ('X' if c == 10 else str(c))


# ---- decode ---------------------------------------------------------------------------------------------------------
def decode(a):
    from PIL import Image, ImageOps
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        print('pillow-heif missing: HEIC photos will be skipped', file=sys.stderr)
    photos, out = Path(a.photos), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    labels = {}
    for folder in sorted(p for p in photos.iterdir() if p.is_dir() and not p.name.startswith('_')):
        if a.only and a.only not in folder.name:
            continue
        files = sorted(f for f in folder.iterdir() if f.suffix.lower() in ('.heic', '.jpg', '.jpeg', '.png'))
        found, per_photo = {}, {}
        with tempfile.TemporaryDirectory() as tmp:
            for f in files:
                try:
                    img = ImageOps.exif_transpose(Image.open(f)).convert('L')
                except Exception as e:  # noqa: BLE001
                    per_photo[f.name] = f'unreadable: {e}'
                    continue
                for s in SCALES:
                    im = img
                    if s and max(img.size) > s:
                        k = s / max(img.size)
                        im = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
                    (Path(tmp) / f'{f.stem}__{s or 0}__{im.width}x{im.height}.gray').write_bytes(im.tobytes())
            r = subprocess.run(['node', str(HERE / 'decode.mjs'), a.zxing, tmp], capture_output=True, text=True)
            if r.returncode:
                print(r.stderr, file=sys.stderr)
                sys.exit(1)
            for line in r.stdout.splitlines():
                row = json.loads(line)
                photo = row['file'].split('__')[0]
                for h in row['hits']:
                    c = canonical(h.get('text', '')) if 'text' in h else None
                    if c:
                        found.setdefault(c[0], {'kind': c[1], 'raw': h['text'], 'photos': set()})['photos'].add(photo)
        labels[folder.name] = {
            'photos': len(files),
            'barcodes': [{'code': k, 'kind': v['kind'], 'raw': v['raw'], 'photos': sorted(v['photos']), 'how': 'decoded'}
                         for k, v in found.items()],
        }
        print(folder.name, '->', [b['code'] for b in labels[folder.name]['barcodes']] or 'none', flush=True)
    (out / 'decoded.json').write_text(json.dumps(labels, indent=1))


# ---- look-ups -------------------------------------------------------------------------------------------------------
class Cache:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.requests = {}

    def path(self, source, key):
        return self.root / f'{source}__{re.sub(r"[^A-Za-z0-9_.-]", "_", key)}.json'

    def get(self, source, key):
        p = self.path(source, key)
        return json.loads(p.read_text()) if p.exists() else None

    def put(self, source, key, value):
        self.path(source, key).write_text(json.dumps(value))
        self.requests[source] = self.requests.get(source, 0) + 1


def http(url, accept='application/json'):
    """(status, parsed body or text, headers). Never raises on HTTP errors."""
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': accept})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body, code, hdr = r.read().decode('utf-8', 'replace'), r.status, dict(r.headers)
    except urllib.error.HTTPError as e:
        body, code, hdr = e.read().decode('utf-8', 'replace'), e.code, dict(e.headers)
    except Exception as e:  # noqa: BLE001
        return 0, str(e), {}
    try:
        return code, json.loads(body), hdr
    except ValueError:
        return code, body, hdr


def wikidata_search(statements):
    """Wikidata search API for items holding any of the statements ('P3962=123|P212=...'). Honours Retry-After."""
    url = ('https://www.wikidata.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch='
           + urllib.parse.quote('haswbstatement:' + statements))
    for _ in range(6):
        status, body, hdr = http(url)
        if status != 429:
            break
        wait = next((int(v) for k, v in hdr.items() if k.lower() == 'retry-after' and str(v).isdigit()), 30)
        time.sleep(wait + 1)
    return status, body


def look_upcitemdb(code, cache, state):
    if state.get('upcitemdb_stopped'):
        return {'status': 'not measured'}
    hit = cache.get('upcitemdb', code)
    if hit:
        return hit
    time.sleep(12)  # the trial also throttles bursts (about 6 a minute), apart from its 100 a day
    status, body, hdr = http('https://api.upcitemdb.com/prod/trial/lookup?upc=' + code)
    if status == 429:  # one minute's wait for a burst throttle; a second 429 in a row is taken as the daily limit
        time.sleep(65)
        status, body, hdr = http('https://api.upcitemdb.com/prod/trial/lookup?upc=' + code)
    if status == 429:
        state['upcitemdb_stopped'] = True
        return {'status': 'not measured', 'why': '429'}
    if status != 200 or not isinstance(body, dict):
        return {'status': 'error', 'http': status}
    items = body.get('items') or []
    res = {'status': 'hit' if items else 'miss', 'items': [
        {k: i.get(k) for k in ('title', 'brand', 'category', 'model', 'ean', 'upc')} for i in items[:3]]}
    cache.put('upcitemdb', code, res)
    return res


def look_openlibrary(code, cache, state):
    if not code.startswith(('978', '979')):
        return {'status': 'n/a'}
    hit = cache.get('openlibrary', code)
    if hit:
        return hit
    time.sleep(1)
    status, body, _ = http(f'https://openlibrary.org/isbn/{code}.json')
    if status == 404:
        res = {'status': 'miss'}
    elif status == 200 and isinstance(body, dict):
        res = {'status': 'hit', 'title': body.get('title'), 'publishers': body.get('publishers'),
               'publish_date': body.get('publish_date')}
    else:
        return {'status': 'error', 'http': status}
    cache.put('openlibrary', code, res)
    return res


def spellings(code):
    """Every way Wikidata may spell this code: GTIN as 13 or 12 digits; an ISBN-13 and ISBN-10 bare or hyphenated in
    every plausible split (the hyphen positions depend on the publisher ranges, which are not listed here)."""
    out = {code}
    if code.startswith('0'):
        out.add(code[1:])
    if code.startswith(('978', '979')):
        forms = [code] + ([isbn10(code)] if isbn10(code) else [])
        for f in forms:
            out.add(f)
            lead = 3 if len(f) == 13 else 0
            for g in range(1, 6):
                for pub in range(1, 8):
                    a, b = lead + g, lead + g + pub
                    if b >= len(f) - 1:
                        continue
                    parts = ([f[:3]] if lead else []) + [f[lead:a], f[a:b], f[b:-1], f[-1]]
                    out.add('-'.join(parts))
    return out


def look_wikidata(code, cache, state):
    """Wikidata's own search (haswbstatement, all spellings of the code OR-ed in one request): P3962 GTIN, P212 ISBN-13,
    P957 ISBN-10. The query service would do the same but throttles hard (see the README); this endpoint does not."""
    hit = cache.get('wikidata', code)
    if hit:
        return hit
    time.sleep(1.2)
    props = ['P3962'] + (['P212', 'P957'] if code.startswith(('978', '979')) else [])
    stmts = '|'.join(f'{p}={v}' for v in sorted(spellings(code)) for p in props)
    status, body = wikidata_search(stmts)
    if status != 200 or not isinstance(body, dict):
        return {'status': 'error', 'http': status}
    hits = body['query']['search']
    res = {'status': 'hit' if hits else 'miss', 'items': [{'qid': h['title']} for h in hits]}
    cache.put('wikidata', code, res)
    return res


def look_opf(code, cache, state):
    hit = cache.get('opf', code)
    if hit:
        return hit
    time.sleep(1)
    status, body, _ = http(f'https://world.openproductsfacts.org/api/v2/product/{code}.json?fields=code,product_name,brands')
    if status == 404 or (isinstance(body, dict) and body.get('status') == 0):
        res = {'status': 'miss'}
    elif status == 200 and isinstance(body, dict):
        p = body.get('product') or {}
        res = {'status': 'hit', 'name': p.get('product_name'), 'brands': p.get('brands')}
    else:
        return {'status': 'error', 'http': status}
    cache.put('opf', code, res)
    return res


def look_musicbrainz(code, cache, state):
    hit = cache.get('musicbrainz', code)
    if hit:
        return hit
    time.sleep(1.1)
    status, body, _ = http('https://musicbrainz.org/ws/2/release?fmt=json&limit=3&query=barcode:' + code)
    if status != 200 or not isinstance(body, dict):
        return {'status': 'error', 'http': status}
    rel = body.get('releases') or []
    res = {'status': 'hit' if rel else 'miss', 'items': [{'title': r.get('title')} for r in rel]}
    cache.put('musicbrainz', code, res)
    return res


SOURCES = {'upcitemdb': look_upcitemdb, 'openlibrary': look_openlibrary, 'wikidata': look_wikidata,
           'opf': look_opf, 'musicbrainz': look_musicbrainz}


def lookup(a):
    labels = json.loads(Path(a.labels).read_text())
    out = Path(a.out)
    cache = Cache(out / 'cache')
    wanted = a.sources.split(',')
    codes = sorted({b['code'] for v in labels.values() for b in v['barcodes']})
    state, results = {}, {}
    for c in codes:
        results[c] = {}
        for s in wanted:
            if s == 'musicbrainz' and not a.music:
                continue
            results[c][s] = SOURCES[s](c, cache, state)
        print(c, {s: r['status'] for s, r in results[c].items()}, flush=True)
    f = out / 'lookups.json'  # merge with earlier runs, so sources can be asked in separate runs
    old = json.loads(f.read_text()) if f.exists() else {'results': {}, 'requests': {}}
    for c, per in results.items():
        old['results'].setdefault(c, {}).update(per)
    for src, n in cache.requests.items():
        old['requests'][src] = old['requests'].get(src, 0) + n
    f.write_text(json.dumps(old, indent=1))
    print('requests this run:', cache.requests)


def tmdbmatch(a):
    """For each TMDB ref: does a Wikidata item carry it (P4947 movie, P4983 TV)? Same search endpoint as look_wikidata."""
    refs = sorted({r.strip() for r in Path(a.refs).read_text().split() if re.match(r'^tmdb_(movie|tv):[0-9]+$', r.strip())})
    cache = Cache(Path(a.out) / 'cache')
    res = {}
    for ref in refs:
        kind, n = ref.split(':')
        hit = cache.get('wikidata_tmdb', ref)
        if hit is None:
            time.sleep(2)
            prop = 'P4947' if kind == 'tmdb_movie' else 'P4983'
            status, body = wikidata_search(f'{prop}={n}')
            if status != 200 or not isinstance(body, dict):
                res[ref] = {'status': 'error', 'http': status}
                continue
            hit = {'qids': [h['title'] for h in body['query']['search']]}
            cache.put('wikidata_tmdb', ref, hit)
        res[ref] = {'status': 'match' if hit['qids'] else 'no match', **hit}
    (Path(a.out) / 'tmdbmatch.json').write_text(json.dumps(res, indent=1))
    print({'refs': len(refs), 'matched': sum(r['status'] == 'match' for r in res.values()), 'requests': cache.requests})


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return ((c - m) / d, (c + m) / d)


def coverage(a):
    """results.json: {folder: {"kind": str, "primary": code or null, "verdicts": {source: right|work|wrong|miss|n/a|not measured}}}.
    Only items with a primary (retail) barcode are in the denominator. 'right' = the right release; 'work' = right work,
    edition wrong or not stated; the union takes the best verdict over the sources named in --union."""
    res = json.loads(Path(a.results).read_text())
    union = a.union.split(',')
    sources = sorted({s for v in res.values() for s in v.get('verdicts', {})})
    rows = {k: [v for v in res.values() if v['kind'] == k and v.get('primary')] for k in sorted({v['kind'] for v in res.values()})}
    rows['ALL'] = [v for v in res.values() if v.get('primary')]
    print(f'items without a barcode: {sum(1 for v in res.values() if not v.get("primary"))} of {len(res)}')
    for kind, items in rows.items():
        n = len(items)
        if not n:
            continue
        line = {s: sum(v['verdicts'].get(s) == 'right' for v in items) for s in sources}
        line['union'] = sum(any(v['verdicts'].get(s) == 'right' for s in union) for v in items)
        work = sum(any(v['verdicts'].get(s) in ('right', 'work') for s in union) for v in items)
        lo, hi = wilson(line['union'], n)
        print(f'{kind:14} n={n:3}', ' '.join(f'{s}={c}' for s, c in line.items()),
              f'union right {line["union"]}/{n} = {100 * line["union"] / n:.0f}% (95% {100 * lo:.0f}-{100 * hi:.0f}); right or work {work}')


def tokens(a):
    import tiktoken
    enc = tiktoken.get_encoding('cl100k_base')
    texts = json.loads(Path(a.texts).read_text())
    n = [len(enc.encode(t)) for t in texts]
    print(json.dumps({'texts': len(n), 'total': sum(n), 'mean': sum(n) / max(len(n), 1), 'max': max(n, default=0)}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('decode')
    d.add_argument('--photos', required=True)
    d.add_argument('--out', required=True)
    d.add_argument('--zxing', required=True, help='path to node_modules/zxing-wasm')
    d.add_argument('--only')
    d.set_defaults(fn=decode)
    l = sub.add_parser('lookup')
    l.add_argument('--labels', required=True)
    l.add_argument('--out', required=True)
    l.add_argument('--sources', default='upcitemdb,openlibrary,wikidata,opf')
    l.add_argument('--music', action='store_true', help='also ask MusicBrainz (only if the set has music)')
    l.set_defaults(fn=lookup)
    m = sub.add_parser('tmdbmatch')
    m.add_argument('--refs', required=True)
    m.add_argument('--out', required=True)
    m.set_defaults(fn=tmdbmatch)
    c = sub.add_parser('coverage')
    c.add_argument('--results', required=True)
    c.add_argument('--union', default='upcitemdb,openlibrary,wikidata', help='sources in the union (not Open Products Facts)')
    c.set_defaults(fn=coverage)
    t = sub.add_parser('tokens')
    t.add_argument('--texts', required=True)
    t.set_defaults(fn=tokens)
    args = ap.parse_args()
    args.fn(args)
