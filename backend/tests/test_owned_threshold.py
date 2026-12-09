"""scripts/owned_threshold.py on a made-up CSV: pg_trgm's similarity, precision and recall per threshold, the report,
and plain errors for a bad file. No database, no network."""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / 'scripts' / 'owned_threshold.py'
_spec = importlib.util.spec_from_file_location('owned_threshold', SCRIPT)
ot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ot)

CSV = """name_a,name_b,same
Spirited Away,spirited away,yes
"Scarecrow, straw, garden",Scarecrow straw garden,true
Blue ceramic teapot,Teapot,1
"Scarecrow, straw",Scarecrow felt,no
Teapot,Teacup,different
Lego Castle,Toaster,0
"""


@pytest.fixture
def pairs(tmp_path):
    p = tmp_path / 'pairs.csv'
    p.write_text(CSV, encoding='utf-8')
    return ot.read_pairs(p)


def test_similarity_is_pg_trgms():
    assert ot.similarity('Spirited Away', 'spirited away') == 1.0
    assert ot.similarity('Scarecrow, straw, garden', 'Scarecrow straw garden') == 1.0   # punctuation is not a word
    assert ot.similarity('word', 'word') == 1.0 and ot.similarity('abc', 'xyz') == 0.0
    assert ot.similarity('', 'x') == 0.0
    assert ot.trigrams('cat') == {'  c', ' ca', 'cat', 'at '}
    assert round(ot.similarity('cat', 'cart'), 4) == round(2 / 7, 4)   # shared {"  c", " ca"} of 7 in all


def test_labels_read_both_ways(pairs):
    assert [p[2] for p in pairs] == [True, True, True, False, False, False]


def test_precision_and_recall_per_threshold(pairs):
    rows = {r['threshold']: r for r in ot.table(pairs)}
    assert min(rows) == 0.2 and max(rows) == 0.9 and len(rows) == 15
    high = rows[0.9]
    assert (high['tp'], high['fn']) == (2, 1) and high['fp'] == 0 and high['precision'] == 1.0
    assert high['recall'] == pytest.approx(2 / 3)
    low = rows[0.2]
    assert low['tp'] + low['fn'] == 3 and low['fp'] + low['tn'] == 3
    assert low['recall'] >= high['recall']   # a lower threshold asks about more


def test_the_report_lists_pairs_and_thresholds(pairs, capsys, tmp_path):
    p = tmp_path / 'pairs.csv'
    p.write_text(CSV, encoding='utf-8')
    assert ot.main([str(p)]) == 0
    out = capsys.readouterr().out
    assert '3 same, 3 different' in out and '0.45' in out and 'Spirited Away | spirited away' in out


@pytest.mark.parametrize('text,msg', [
    ('name_a,name_b,same\na,b,maybe\n', 'line 2'),
    ('name_a,name_b,same\n', 'no pairs'),
])
def test_a_bad_file_says_why(tmp_path, capsys, text, msg):
    p = tmp_path / 'bad.csv'
    p.write_text(text, encoding='utf-8')
    assert ot.main([str(p)]) == 1
    assert msg in capsys.readouterr().err
    assert ot.main([str(tmp_path / 'missing.csv')]) == 1
