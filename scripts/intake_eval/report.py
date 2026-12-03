"""The S13 numbers, from the real run, the judgments, the owner's overrides and the feasibility test's saved files.

    py -3.13 scripts/intake_eval/report.py          # prints the tables, writes exports/s13/summary.json

Judge scores and corrected scores (overrides from review.py) are always reported separately. The baseline is
recomputed from the test's own cards and cached judgments, so every column goes through the same code.
"""
import argparse
import statistics
from collections import Counter
from pathlib import Path

import common
import judge_app

OVERRIDES = common.OUT / 'overrides.json'
GRADES = common.OUT / 'grades.json'   # follow-up question and catalog grades, first pass; overridable
JUDGED = ('identity', 'fields_to_fix', 'accept', 'invented', 'tmdb_top_match')


def median(values: list):
    """The middle value, upper of the two for an even count, as score.py takes it."""
    return sorted(values)[len(values) // 2]


def under(path: str, accepted: list[str]) -> bool:
    return any(path == a or path.startswith(a + ' > ') for a in accepted)


def load(test_dir: Path, tags: tuple = ()) -> dict:
    """{'photos': {photo: answer}, 'runs': {run: {photo: row}}}. A row holds the card, the judge's verdict, the code
    checks and the call's cost and time."""
    score, _ = judge_app.load_original(test_dir)
    answers = score.load_answers()
    mapping = common.read_json(common.HERE / 'category_map.json')
    runs: dict[str, dict] = {}

    old_cache = {d['key']: d['judgment'] for d in common.lines(test_dir / 'results' / 'judgments.jsonl')}
    new_cache = {d['key']: d['judgment'] for d in common.lines(common.OUT / 'judgments.jsonl')}
    again = {d['key']: d['judgment'] for d in common.lines(common.OUT / 'judgments_rejudge.jsonl')}
    for run, rows in score.load_runs().items():
        if run not in judge_app.BASELINE:
            continue
        for r in rows:
            ans = answers.get(r['photo'])
            if not ans or 'card' not in r:
                continue
            base = {'card': r['card'], 'tmdb': r['tmdb'], 'cost_usd': r['cost_usd'], 'model_ms': r['latency_ms'],
                    'sealed_ok': r['card']['condition'].startswith('sealed') == ans['condition'].lower().startswith('sealed'),
                    'category_old': score.category_ok(r['card']['category'], ans['category'])}
            k = score.key(run, r, ans)
            runs.setdefault(run, {})[r['photo']] = {**base, 'judge': old_cache.get(k)}
            if k in again:
                runs.setdefault(f'{run} (rejudged)', {})[r['photo']] = {**base, 'judge': again[k]}

    for tag in ('real', *tags):
        load_app(runs, tag, answers, mapping, new_cache, score)
    return {'answers': answers, 'runs': runs}


def load_app(runs: dict, tag: str, answers: dict, mapping: dict, new_cache: dict, score) -> None:
    """Adds the app's run in exports/s13/<tag>/ as run 'app' (tag real) or 'app <tag>'."""
    name = judge_app.run_name(tag)
    results = common.read_json(common.OUT / tag / 'results.json') or {'photos': []}
    for res in results['photos']:
        ans = answers[res['photo']]
        row = {'result': res, 'card': res.get('card'), 'judge': None, 'cost_usd': (res.get('usage') or {}).get('cost_usd'),
               'model_ms': (res.get('timing') or {}).get('model_ms'),
               'review_s': (res.get('timing') or {}).get('upload_to_review_s')}
        if res.get('card'):
            shaped = judge_app.app_row(res)
            path = res['card']['category']
            accepted = mapping['translate'][ans['category']]
            row.update(
                tmdb=shaped['tmdb'], judge=new_cache.get(score.key(name, shaped, ans)),
                sealed_ok=res['card']['condition'].startswith('sealed') == ans['condition'].lower().startswith('sealed'),
                category_strict=under(path, accepted),
                category_rules=under(path, accepted + mapping['redesign_rules'].get(res['photo'], [])))
        runs.setdefault(name, {})[res['photo']] = row


def verdict(row: dict, over: dict) -> dict:
    """One card's graded values: the judge and code checks, with the owner's overrides on top."""
    j = row.get('judge') or {}
    v = {'identity': j.get('identity'), 'fields_to_fix': j.get('fields_to_fix'), 'accept': j.get('accept'),
         'invented': bool(j.get('invented_details')) if j else None, 'tmdb_top_match': j.get('tmdb_top_match'),
         'category_strict': row.get('category_strict', row.get('category_old')),
         'category_rules': row.get('category_rules', row.get('category_old')), 'sealed_ok': row.get('sealed_ok')}
    v.update({k: over[k] for k in v if k in over})
    return v


def pct(n: int, d: int) -> str:
    return f'{100 * n / d:.0f}% ({n}/{d})' if d else '-'


def metrics(rows: dict, over: dict) -> dict:
    vs = [verdict(r, over.get(p, {})) for p, r in rows.items() if r.get('card')]
    judged = [v for v in vs if v['identity']]
    n, m = len(vs), len(judged)
    tm = [v['tmdb_top_match'] for v in judged if v['tmdb_top_match'] != 'n/a']
    costs = [r['cost_usd'] for r in rows.values() if r.get('cost_usd') is not None]
    ms = [r['model_ms'] for r in rows.values() if r.get('model_ms') is not None]
    review = [r['review_s'] for r in rows.values() if r.get('review_s') is not None]
    return {
        'Cards': f'{n}/26', 'Judged': f'{m}/{n}',
        'Category right': pct(sum(v['category_strict'] for v in vs), n),
        'Category right, redesign rules': pct(sum(v['category_rules'] for v in vs), n),
        'Exact item': pct(sum(v['identity'] == 'exact' for v in judged), m),
        'Exact or close': pct(sum(v['identity'] != 'wrong' for v in judged), m),
        'Accept as is': pct(sum(v['accept'] == 'as is' for v in judged), m),
        'As is or 1 edit': pct(sum(v['accept'] in ('as is', '1 edit') for v in judged), m),
        'Cards with invented details': f'{sum(v["invented"] for v in judged)}/{m}' if m else '-',
        'Sealed/opened right': pct(sum(v['sealed_ok'] for v in vs), n),
        'TMDB top match (judge)': f'{sum(t == "correct" for t in tm)} of {len(tm)}' if tm else '-',
        'Cost / 1,000 photos': f'${statistics.mean(costs) * 1000:.2f}' if costs else '-',
        'Median model call': f'{median(ms) / 1000:.1f} s' if ms else '-',
        'Median upload to review': f'{median(review):.1f} s' if review else '-',
    }


def table(columns: dict[str, dict]) -> str:
    keys = list(next(iter(columns.values())))
    out = ['| Metric | ' + ' | '.join(columns) + ' |', '|' + '---|' * (len(columns) + 1)]
    out += ['| ' + k + ' | ' + ' | '.join(c.get(k, '-') for c in columns.values()) + ' |' for k in keys]
    return '\n'.join(out)


def summary(data: dict, overrides: dict) -> dict:
    order = ['luna_full', 'luna_small', 'app', *[r for r in data['runs'] if r.startswith('app ')],
             'luna_full (rejudged)', 'luna_small (rejudged)']
    runs = [r for r in order if r in data['runs']]
    return {'judge': {r: metrics(data['runs'][r], {}) for r in runs},
            'corrected': {r: metrics(data['runs'][r], overrides.get(r, {})) for r in runs}}


def usage_summary(rows: dict) -> dict:
    """Tokens and cost of the app's calls, with and without prompt caching."""
    us = [r['result']['usage'] for r in rows.values() if r['result'].get('usage')]
    if not us:
        return {}
    price = {'input': 0.10, 'cached': 0.01, 'output': 0.50}   # app/ai.py PRICING['gpt-6-luna']
    n = len(us)
    total = {k: sum(u.get(k, 0) for u in us) for k in ('input_tokens', 'cached_tokens', 'output_tokens', 'calls', 'cost_usd')}
    cold = (total['input_tokens'] * price['input'] + total['output_tokens'] * price['output']) / 1e6
    return {'photos': n, 'calls': total['calls'], 'mean_input': round(total['input_tokens'] / n),
            'mean_cached': round(total['cached_tokens'] / n), 'mean_output': round(total['output_tokens'] / n),
            'per_1000_actual': round(total['cost_usd'] / n * 1000, 3), 'per_1000_without_caching': round(cold / n * 1000, 3),
            'photos_with_cache_hit': sum(u.get('cached_tokens', 0) > 0 for u in us)}


def grade_tallies(overrides: dict) -> dict:
    """Follow-up question, catalog and duplicate grades: the first pass, and with the owner's overrides on top."""
    grades = common.read_json(GRADES, {})
    over = overrides.get('app', {})
    out = {}
    for kind in ('question', 'catalog', 'duplicate'):
        first = Counter(g[kind] for g in grades.values() if g.get(kind))
        fixed = Counter(over.get(p, {}).get(kind) or g.get(kind) for p, g in grades.items() if g.get(kind))
        out[kind] = {'first pass': dict(first), 'corrected': dict(fixed)}
    return out


def names_only(data: dict) -> dict:
    """Category accuracy of the side test without category descriptions (ablate_categories.py)."""
    rows = common.read_json(common.OUT / 'ablation.json', {})
    if not rows:
        return {}
    mapping = common.read_json(common.HERE / 'category_map.json')
    strict = rules = 0
    for p, r in rows.items():
        accepted = mapping['translate'][data['answers'][p]['category']]
        strict += under(r['category'], accepted)
        rules += under(r['category'], accepted + mapping['redesign_rules'].get(p, []))
    return {'category_strict': pct(strict, len(rows)), 'category_rules': pct(rules, len(rows)),
            'mean_input': round(sum(r['usage']['input_tokens'] for r in rows.values()) / len(rows))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--test-dir', type=Path, default=common.DEFAULT_TEST_DIR)
    ap.add_argument('--tags', nargs='*', default=[], help='more run folders under exports/s13/, as columns after "app"')
    ap.add_argument('--out', default='summary.json', help='file under exports/s13/ for the numbers')
    args = ap.parse_args()
    data = load(args.test_dir, tuple(args.tags))
    overrides = common.read_json(OVERRIDES, {})
    s = summary(data, overrides)
    s['usage'] = {r: usage_summary(rows) for r, rows in data['runs'].items() if r.startswith('app')}
    s['usage'] = s['usage'].get('app') if list(s['usage']) == ['app'] else s['usage']
    s['reviewed'] = {run: sum(bool(v.get('reviewed')) for v in photos.values()) for run, photos in overrides.items()}
    s['overridden'] = {run: sorted(p for p, v in photos.items() if any(k in v for k in JUDGED + (
        'category_strict', 'category_rules', 'sealed_ok'))) for run, photos in overrides.items()}
    s['grades'] = grade_tallies(overrides)
    s['names_only'] = names_only(data)
    common.write_json(common.OUT / args.out, s)
    print('## Judge scores\n')
    print(table(s['judge']))
    print('\n## With my corrections\n')
    print(table(s['corrected']))
    print('\nusage:', s['usage'])
    for kind, tallies in s['grades'].items():
        print(f'{kind}:', tallies)
    print('names only:', s['names_only'])
    print('reviewed:', s['reviewed'], 'overridden:', s['overridden'])
    print(f'spent: ${common.spent():.4f}')


if __name__ == '__main__':
    main()
