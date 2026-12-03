"""Judges the app's cards with the feasibility test's own judge: score.py's model, prompt, verdict schema, effort and
input shape, imported from the test folder rather than copied. Run with the Python that ran that test:

    py -3.13 scripts/intake_eval/judge_app.py                       # the app's cards from the real run
    py -3.13 scripts/intake_eval/judge_app.py --tag edge1024        # cards from another run folder
    py -3.13 scripts/intake_eval/judge_app.py --rejudge-baseline    # and the old Luna cards again, to see judge drift

Judgments are cached in exports/s13/, so a re-run only judges new cards. One attempt per card; run it again to judge
any that failed. Nothing is written into the test folder.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import common

sys.dont_write_bytecode = True

# The card as the baseline judge saw it: the same fields in the same order (the app adds category_id).
CARD_FIELDS = ('item_count', 'category', 'name', 'brand_or_maker', 'franchise_or_series', 'edition_or_model',
               'platform_or_format', 'attributes', 'condition', 'bundle_contents', 'catalog', 'catalog_query',
               'confidence', 'ask_user')
MAX_CALL_USD = 0.02
BASELINE = ('luna_full', 'luna_small')


def load_original(test_dir: Path):
    sys.path.insert(0, str(test_dir))
    import llm  # noqa: PLC0415
    import score  # noqa: PLC0415
    return score, llm


def run_name(tag: str) -> str:
    """The run's name in the judgments cache and the report: 'app' for the S13 folder, 'app <tag>' for the others."""
    return 'app' if tag == 'real' else f'app {tag}'


def app_row(res: dict) -> dict:
    """An app result in the shape of a feasibility card row: the card, and the catalog's top 3 TMDB matches."""
    found = ((res.get('catalog') or {}).get('body') or {})
    matches = []
    for c in (found.get('candidates') or []) if isinstance(found, dict) else []:
        if c['source'] == 'tmdb':
            kind, ident = c['ref'].removeprefix('tmdb_').split(':')
            matches.append({'kind': kind, 'id': int(ident), 'title': c['title'], 'year': str(c['year'] or '')})
    return {'photo': res['photo'], 'card': {k: res['card'][k] for k in CARD_FIELDS}, 'tmdb': matches[:3]}


def judge(score, llm, rows: list[tuple[str, dict]], answers: dict, cache_path: Path) -> None:
    cache = {d['key']: d['judgment'] for d in common.lines(cache_path)}
    todo = [(run, r) for run, r in rows if score.key(run, r, answers[r['photo']]) not in cache]
    print(f'{len(todo)} to judge with {score.JUDGE_MODEL}, {len(rows) - len(todo)} cached ({cache_path.name})')

    def one(t):
        run, r = t
        ans = answers[r['photo']]
        user = json.dumps({'answer_key': ans, 'card': r['card'], 'tmdb_matches': r['tmdb']}, ensure_ascii=False)
        common.check_budget(MAX_CALL_USD * 4)   # four calls may be in flight
        try:
            j, rec = llm.parse(score.JUDGE_MODEL, score.JUDGE, user, score.Judgment, effort='low',
                               log=common.OUT / 'judge_usage.jsonl', tag=f'judge:{run}:{r["photo"]}')
        except Exception as e:  # noqa: BLE001 - no retry loop: reported, and judged on the next run
            print(f'  {run} {r["photo"]}: judging failed ({type(e).__name__})')
            return False
        common.record('judge', rec['cost_usd'], model=score.JUDGE_MODEL, tag=f'{run}:{r["photo"]}')
        common.append(cache_path, {'key': score.key(run, r, ans), 'run': run, 'photo': r['photo'],
                                   'judgment': j.model_dump()})
        return True

    with ThreadPoolExecutor(4) as ex:
        done = list(ex.map(one, todo))
    print(f'judged {sum(done)} of {len(todo)}; spent so far ${common.spent():.4f}')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--test-dir', type=Path, default=common.DEFAULT_TEST_DIR)
    ap.add_argument('--tag', default='real', help='results folder under exports/s13/ (run.py --tag, or edge<N> with --edge)')
    ap.add_argument('--rejudge-baseline', action='store_true')
    args = ap.parse_args()
    if not common.read_json(common.HERE / 'category_map.json')['approved']:
        raise SystemExit('category_map.json is not approved yet: no scoring before that')
    if not os.environ.get('OPENAI_API_KEY'):
        for line in (common.ROOT / '.env').read_text(encoding='utf-8').splitlines():
            if line.startswith('OPENAI_API_KEY='):
                os.environ['OPENAI_API_KEY'] = line.split('=', 1)[1].strip().strip('"')
    score, llm = load_original(args.test_dir)
    answers = score.load_answers()
    results = common.read_json(common.OUT / args.tag / 'results.json')
    rows = [(run_name(args.tag), app_row(r)) for r in results['photos'] if r.get('card')]
    judge(score, llm, rows, answers, common.OUT / 'judgments.jsonl')
    if args.rejudge_baseline:
        runs = score.load_runs()
        old = [(run, r) for run in BASELINE for r in runs[run] if 'card' in r and r['photo'] in answers]
        judge(score, llm, old, answers, common.OUT / 'judgments_rejudge.jsonl')


if __name__ == '__main__':
    main()
