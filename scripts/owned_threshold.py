"""Pick Already own it?'s close-name threshold from evidence (AO; the Eval after D1's import).

Input: a CSV of hand-labelled pairs of item names, columns `name_a,name_b,same`, where `same` says whether the two
names are the same thing (yes/no, true/false, 1/0, same/different). Label 30 to 50 pairs from your own items: the
"same" ones written two ways (a model's reading and your typing), the "different" ones things that merely share
words (Scarecrow, straw vs Scarecrow, felt). The CSV holds your own item names: keep it out of the repo (exports/).

Output: every pair's similarity, then precision and recall for each threshold from 0.20 to 0.90. A pair counts as
"asked" when its similarity is at or above the threshold, as owned_matches() does in the database.

The similarity is pg_trgm's, computed here (no database, no network): each word (a run of letters and digits) is
lowercased, padded with two spaces in front and one behind, and cut into trigrams; similarity is the shared trigrams
over all trigrams (as sets). tests/db/test_already_own_it.py checks it against Postgres.

    .venv/Scripts/python -I scripts/owned_threshold.py exports/owned_pairs.csv
"""
import argparse
import csv
import re
import sys
from pathlib import Path

YES = {'yes', 'y', 'true', 't', '1', 'same'}
NO = {'no', 'n', 'false', 'f', '0', 'different', 'diff'}
WORD = re.compile(r'[^\W_]+')   # letters and digits, any script (pg_trgm's isalnum words)


def trigrams(text: str) -> set[str]:
    out: set[str] = set()
    for word in WORD.findall(text.lower()):
        padded = f'  {word} '
        out.update(padded[i:i + 3] for i in range(len(padded) - 2))
    return out


def similarity(a: str, b: str) -> float:
    ta, tb = trigrams(a), trigrams(b)
    if not ta or not tb:
        return 0.0
    shared = len(ta & tb)
    return shared / (len(ta) + len(tb) - shared)


def read_pairs(path: Path) -> list[tuple[str, str, bool]]:
    pairs = []
    with path.open(newline='', encoding='utf-8-sig') as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            label = (row.get('same') or '').strip().lower()
            if label not in YES | NO:
                raise ValueError(f'line {n}: "same" must be yes or no, not {row.get("same")!r}')
            pairs.append(((row.get('name_a') or '').strip(), (row.get('name_b') or '').strip(), label in YES))
    if not pairs:
        raise ValueError('no pairs in the file (columns: name_a,name_b,same)')
    return pairs


def thresholds(lo: float = 0.20, hi: float = 0.90, step: float = 0.05) -> list[float]:
    count = round((hi - lo) / step) + 1
    return [round(lo + i * step, 2) for i in range(count)]


def score(scored: list[tuple[float, bool]], t: float) -> dict:
    tp = sum(1 for s, same in scored if same and s >= t)
    fp = sum(1 for s, same in scored if not same and s >= t)
    fn = sum(1 for s, same in scored if same and s < t)
    tn = sum(1 for s, same in scored if not same and s < t)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    return {'threshold': t, 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn, 'precision': precision, 'recall': recall}


def table(pairs: list[tuple[str, str, bool]]) -> list[dict]:
    scored = [(similarity(a, b), same) for a, b, same in pairs]
    return [score(scored, t) for t in thresholds()]


def pct(x: float | None) -> str:
    return '  n/a' if x is None else f'{x * 100:5.1f}'


def report(pairs: list[tuple[str, str, bool]]) -> str:
    lines = ['Pairs, most similar first:', '']
    for s, a, b, same in sorted(((similarity(a, b), a, b, same) for a, b, same in pairs), reverse=True):
        lines.append(f'  {s:.3f}  {"same" if same else "diff"}  {a} | {b}')
    lines += ['', f'{sum(p[2] for p in pairs)} same, {sum(not p[2] for p in pairs)} different', '',
              'threshold  asked-same  asked-diff  missed-same  precision %  recall %']
    for r in table(pairs):
        lines.append(f'     {r["threshold"]:.2f}  {r["tp"]:10}  {r["fp"]:10}  {r["fn"]:11}  {pct(r["precision"]):>11}  '
                     f'{pct(r["recall"]):>8}')
    return '\n'.join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('csv', type=Path, help='labelled pairs: name_a,name_b,same')
    args = ap.parse_args(argv)
    try:
        print(report(read_pairs(args.csv)))
    except (OSError, ValueError) as e:
        print(f'owned_threshold: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
