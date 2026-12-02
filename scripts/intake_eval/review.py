"""Spot-check page for the S13 run: each photo beside my answer, the app's card, what the catalog and duplicate check
did, and the judge's verdict, with controls to overrule any of it. The feasibility cards sit underneath, so the
baseline can be corrected by the same standard.

    py -3.13 scripts/intake_eval/review.py       # http://127.0.0.1:8453, local only; photos never leave this machine

Every save writes exports/s13/overrides.json. report.py then shows judge scores and corrected scores side by side.
"""
import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import common
import report

PORT = 8453


def payload(test_dir: Path) -> dict:
    data = report.load(test_dir)
    overrides = common.read_json(report.OVERRIDES, {})
    grades = common.read_json(report.GRADES, {})
    runs = [r for r in ('app', 'luna_small', 'luna_full') if r in data['runs']]
    photos = []
    for p, ans in sorted(data['answers'].items()):
        rows = {}
        for run in runs:
            row = data['runs'][run].get(p)
            if not row:
                continue
            res = row.get('result') or {}
            rows[run] = {
                'card': row.get('card'), 'judge': row.get('judge'), 'values': report.verdict(row, {}),
                'override': overrides.get(run, {}).get(p, {}),
                'flow': {k: res.get(k) for k in ('status', 'attempts', 'job_errors', 'catalog', 'preselected',
                                                 'blocked_until_choice', 'release_calls', 'checks', 'errors', 'timing',
                                                 'sent_item')} | {'ui': res.get('ui')} if res else None,
                'tmdb': row.get('tmdb'),
            }
        photos.append({'photo': p, 'answer': ans, 'runs': rows, 'grade': grades.get(p, {})})
    return {'photos': photos, 'summary': report.summary(data, overrides)}


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><title>S13 intake review</title>
<style>
:root{--bg:#f6f5f2;--card:#fff;--ink:#1d1d1f;--mute:#6b6b70;--line:#dcdad5;--acc:#2f6f5e;--warn:#b5651d;--bad:#a33a2e}
@media (prefers-color-scheme:dark){:root{--bg:#18191b;--card:#232427;--ink:#ececee;--mute:#9a9aa1;--line:#3a3b3f;--acc:#6cc3a8;--warn:#e0a060;--bad:#ec8b7e}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--ink)}
header{display:flex;gap:12px;align-items:center;padding:10px 20px;border-bottom:1px solid var(--line);flex-wrap:wrap}
#strip{display:flex;gap:4px;flex-wrap:wrap;margin-left:auto}
button{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:7px;padding:5px 9px;cursor:pointer}
#strip button{width:30px;height:28px;padding:0;font-size:11px}#strip button.done{background:var(--acc);color:#fff;border-color:var(--acc)}#strip button.cur{outline:2px solid var(--ink)}
main{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:20px;padding:16px 20px}
@media (max-width:900px){main{grid-template-columns:1fr}}
.left{position:sticky;top:12px;align-self:start}img{width:100%;max-height:72vh;object-fit:contain;background:#000;border-radius:10px}
.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin-bottom:12px;overflow-wrap:anywhere}
h2{font-size:15px;margin:0 0 8px}h3{font-size:13px;margin:12px 0 4px;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
dl{display:grid;grid-template-columns:150px 1fr;gap:2px 10px;margin:0}dt{color:var(--mute)}dd{margin:0}
.ctl{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px}
label{display:flex;flex-direction:column;gap:3px;font-size:12px;color:var(--mute)}
select,input,textarea{font:inherit;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:7px;padding:6px}
.changed{border-color:var(--warn)!important;border-width:2px!important}
.save{background:var(--acc);color:#fff;border-color:var(--acc);font-weight:600;padding:9px 16px;margin-top:10px}
.bad{color:var(--bad);font-weight:600}.ok{color:var(--acc)}summary{cursor:pointer;font-weight:600}
table{border-collapse:collapse;font-size:12px;width:100%}td,th{border:1px solid var(--line);padding:3px 7px;text-align:left}
#sum{padding:0 20px 20px}
</style></head><body>
<header><b>S13 intake review</b><span id="prog"></span><div id="strip"></div></header>
<main><div class="left"><img id="img" alt=""><div class="box" id="answer"></div></div><div id="right"></div></main>
<details id="sum"><summary>Scores: judge and corrected</summary><div id="tables"></div></details>
<script>
let D, i = 0;
const $ = (id) => document.getElementById(id);
function el(tag, props = {}, ...kids) {  // all text goes in as text nodes: cards are model output
  const n = Object.assign(document.createElement(tag), props);
  for (const k of kids) if (k !== null && k !== undefined) n.append(k);
  return n;
}
const show1 = (v) => v === null || v === undefined || v === '' ? '—' : Array.isArray(v)
  ? (v.length ? v.map((x) => typeof x === 'object' ? (x.key ? x.key + ': ' + x.value : JSON.stringify(x)) : x).join('; ') : '—')
  : typeof v === 'object' ? JSON.stringify(v) : String(v);
const list = (obj) => { const dl = el('dl'); for (const [k, v] of obj) dl.append(el('dt', {textContent: k}), el('dd', {textContent: show1(v)})); return dl; };
const YN = [['true', 'right'], ['false', 'wrong']];
const CONTROLS = [
  ['identity', 'Identity', [['exact'], ['close'], ['wrong']]],
  ['accept', 'Accept', [['as is'], ['1 edit'], ['more edits'], ['wrong item']]],
  ['fields_to_fix', 'Fields to fix', null],
  ['invented', 'Invented details?', [['true', 'yes'], ['false', 'no']]],
  ['category_strict', 'Category (translated key)', YN],
  ['category_rules', 'Category (redesign rules)', YN],
  ['sealed_ok', 'Sealed/opened', YN],
  ['tmdb_top_match', 'TMDB top match', [['correct'], ['wrong'], ['n/a']]],
];
const QUESTION = [['right'], ['partly'], ['wrong'], ['not needed'], ['none asked, one needed'], ['none asked, fine']];
const CATALOG = [['correct'], ['wrong'], ['right entry not offered'], ['no entry exists'], ['not searched']];
function select(key, label, opts, value, original) {
  const input = opts ? el('select') : el('input', {type: 'number', min: 0});
  if (opts) { input.append(el('option', {value: '', textContent: '—'}));
    for (const [v, t] of opts) input.append(el('option', {value: v, textContent: t || v})); }
  input.value = value === null || value === undefined ? '' : String(value);
  input.dataset.key = key; input.dataset.original = original === null || original === undefined ? '' : String(original);
  const mark = () => input.classList.toggle('changed', input.value !== input.dataset.original);
  input.addEventListener('change', mark); mark();
  return el('label', {textContent: label}, input);
}
function runBox(run, row, photo) {
  const c = row.card, j = row.judge, o = row.override || {};
  const box = el('div', {className: 'box'});
  if (!c) { box.append(el('h2', {textContent: run + ': no card'}), list([['errors', row.flow && row.flow.errors]])); return box; }
  box.append(el('h2', {textContent: c.name}));
  box.append(list([['category', c.category], ['brand', c.brand_or_maker], ['franchise', c.franchise_or_series],
    ['edition / model', c.edition_or_model], ['platform / format', c.platform_or_format], ['attributes', c.attributes],
    ['condition', c.condition], ['bundle', c.bundle_contents], ['catalog', c.catalog + ' : ' + c.catalog_query],
    ['confidence', c.confidence], ['AI asks', c.ask_user]]));
  const f = row.flow;
  if (f) {
    box.append(el('h3', {textContent: 'App flow'}));
    const found = f.catalog && f.catalog.body;
    const cands = found && found.candidates ? found.candidates.map((x, n) => (x.ref === f.preselected ? '[preselected] ' : '') + (n + 1) + '. ' + x.title + ' (' + (x.year || '?') + ', ' + x.kind + ')') : null;
    const rel = (f.release_calls || []).map((r) => r.body.status + (r.body.similar && r.body.similar.length ? ': ' + r.body.similar.map((s) => s.title + ' / ' + (s.format || '') + ' / ' + (s.edition || '') + ' @' + s.distance).join(', ') : ''));
    const bad = f.checks ? Object.entries(f.checks).filter(([, v]) => !v).map(([k]) => k) : null;
    box.append(list([['one-tap questions', f.ui && f.ui.questions.map((q) => q.question)],
      ['catalog search', f.catalog ? f.catalog.query.title + ' → ' + (found.status || f.catalog.status) + ' ' + (found.strength || '') : 'not searched'],
      ['candidates', cands], ['had to choose', f.blocked_until_choice ? 'yes (harness chose None of these)' : 'no'],
      ['shared release', rel], ['saved checks', bad === null ? 'not saved' : bad.length ? 'FAILED: ' + bad.join(', ') : 'all ' + Object.keys(f.checks).length + ' passed'],
      ['attempts', f.attempts], ['job errors', f.job_errors], ['errors', f.errors], ['upload → review', f.timing && f.timing.upload_to_review_s + ' s']]));
  } else if (row.tmdb && row.tmdb.length) box.append(list([['TMDB', row.tmdb.map((m) => m.title + ' (' + m.year + ')')]]));
  box.append(el('h3', {textContent: 'Judge'}));
  box.append(j ? list([['verdict', j.identity + ', ' + j.accept + ', ' + j.fields_to_fix + ' to fix'], ['reason', j.reason], ['invented', j.invented_details]]) : el('div', {className: 'bad', textContent: 'not judged yet'}));
  box.append(el('h3', {textContent: 'Your verdict (orange = differs from the judge or first-pass grade)'}));
  const ctl = el('div', {className: 'ctl'});
  for (const [key, label, opts] of CONTROLS) {
    const base = row.values[key];
    ctl.append(select(key, label, opts, key in o ? o[key] : base, base));
  }
  if (run === 'app') {
    const g = photo.grade || {};
    ctl.append(select('question', 'Follow-up question', QUESTION, o.question || g.question, g.question));
    ctl.append(select('catalog', 'Catalog match', CATALOG, o.catalog || g.catalog, g.catalog));
    ctl.append(select('duplicate', 'Duplicate suggestion', [['none'], ['false'], ['true']], o.duplicate || g.duplicate, g.duplicate));
  }
  box.append(ctl);
  if (run === 'app' && photo.grade && (photo.grade.question_why || photo.grade.catalog_why))
    box.append(list([['why (question)', photo.grade.question_why], ['why (catalog)', photo.grade.catalog_why]]));
  const note = el('textarea', {rows: 2, value: o.note || '', placeholder: 'note (optional)'});
  note.style.width = '100%'; note.style.marginTop = '8px';
  const msg = el('span', {textContent: o.reviewed ? '  reviewed' : '', className: 'ok'});
  const save = el('button', {className: 'save', textContent: run === 'app' ? 'Save & next' : 'Save'});
  save.onclick = async () => {
    const v = {reviewed: true};
    for (const n of ctl.querySelectorAll('[data-key]')) {
      if (n.value === n.dataset.original || n.value === '') continue;
      const k = n.dataset.key;
      v[k] = k === 'fields_to_fix' ? Number(n.value) : ['invented', 'category_strict', 'category_rules', 'sealed_ok'].includes(k) ? n.value === 'true' : n.value;
    }
    if (note.value.trim()) v.note = note.value.trim();
    const r = await fetch('/api/save', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({run, photo: photo.photo, values: v})});
    if (!r.ok) { msg.textContent = 'save failed ' + r.status; msg.className = 'bad'; return; }
    await reload(); if (run === 'app' && i < D.photos.length - 1) i++; render();
  };
  box.append(note, save, msg);
  return box;
}
function render() {
  const p = D.photos[i];
  $('img').src = '/photo/' + p.photo + '.jpg';
  $('answer').replaceChildren(el('h2', {textContent: p.photo + ' — my answer'}), list(Object.entries(p.answer).filter(([k]) => !['photo', 'edited'].includes(k))));
  const right = $('right'); right.replaceChildren();
  if (p.runs.app) right.append(runBox('app', p.runs.app, p));
  for (const run of ['luna_small', 'luna_full']) if (p.runs[run]) {
    const d = el('details', {}, el('summary', {textContent: 'Feasibility ' + run + ': ' + (p.runs[run].judge ? p.runs[run].judge.identity + ', ' + p.runs[run].judge.accept : '')}), runBox(run, p.runs[run], p));
    d.style.marginBottom = '10px'; right.append(d);
  }
  const strip = $('strip'); strip.replaceChildren();
  D.photos.forEach((x, n) => { const done = x.runs.app && x.runs.app.override.reviewed;
    strip.append(el('button', {textContent: x.photo.slice(-2), title: x.photo, className: (done ? 'done ' : '') + (n === i ? 'cur' : ''), onclick: () => { i = n; render(); }})); });
  $('prog').textContent = D.photos.filter((x) => x.runs.app && x.runs.app.override.reviewed).length + ' / ' + D.photos.length + ' reviewed';
  const tables = $('tables'); tables.replaceChildren();
  for (const [name, cols] of [['Judge', D.summary.judge], ['Corrected', D.summary.corrected]]) {
    const runs = Object.keys(cols); if (!runs.length) continue;
    const t = el('table'); t.append(el('tr', {}, el('th', {textContent: name}), ...runs.map((r) => el('th', {textContent: r}))));
    for (const k of Object.keys(cols[runs[0]])) t.append(el('tr', {}, el('td', {textContent: k}), ...runs.map((r) => el('td', {textContent: cols[r][k]}))));
    tables.append(el('h3', {textContent: name}), t);
  }
}
async function reload() { D = await (await fetch('/api/data')).json(); }
reload().then(render);
</script></body></html>"""


def handler(test_dir: Path, port: int):
    photos = test_dir / 'photos' / 'jpg'

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str = 'text/plain') -> None:
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def _local(self) -> bool:   # a web page elsewhere cannot reach this by pointing a hostname at 127.0.0.1
            return self.headers.get('Host') in (f'127.0.0.1:{port}', f'localhost:{port}')

        def do_GET(self) -> None:
            if not self._local():
                return self._send(403, b'forbidden')
            if self.path == '/':
                self._send(200, PAGE.encode(), 'text/html; charset=utf-8')
            elif self.path == '/api/data':
                self._send(200, json.dumps(payload(test_dir)).encode(), 'application/json')
            elif self.path.startswith('/photo/'):
                p = photos / Path(self.path.removeprefix('/photo/')).name   # .name blocks ../ paths
                if p.suffix == '.jpg' and p.exists():
                    self._send(200, p.read_bytes(), 'image/jpeg')
                else:
                    self._send(404, b'not found')
            else:
                self._send(404, b'not found')

        def do_POST(self) -> None:
            if not self._local() or self.headers.get('Content-Type') != 'application/json':
                return self._send(403, b'forbidden')
            if self.path != '/api/save':
                return self._send(404, b'not found')
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            run, photo = body.get('run'), body.get('photo')
            if run not in ('app', 'luna_small', 'luna_full') or not (photos / f'{Path(str(photo)).name}.jpg').exists():
                return self._send(400, b'unknown run or photo')
            saved = common.read_json(report.OVERRIDES, {})
            saved.setdefault(run, {})[photo] = body['values']
            common.write_json(report.OVERRIDES, saved)
            self._send(200, b'{"ok":true}', 'application/json')

        def log_message(self, *args) -> None:
            pass

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--test-dir', type=Path, default=common.DEFAULT_TEST_DIR)
    ap.add_argument('--port', type=int, default=PORT)
    ap.add_argument('--no-open', action='store_true')
    args = ap.parse_args()
    srv = ThreadingHTTPServer(('127.0.0.1', args.port), handler(args.test_dir, args.port))
    url = f'http://127.0.0.1:{args.port}'
    print(f'Review page: {url}  (Ctrl+C to stop)', flush=True)
    if not args.no_open:
        webbrowser.open(url)
    srv.serve_forever()


if __name__ == '__main__':
    main()
