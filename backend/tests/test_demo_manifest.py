"""D1: the demo import's manifest rules and the importer's planning, with no network and no database.

The same validator (scripts/demo/manifest.py) runs on the committed sample and, when it exists, on Ethan's real
manifest (gitignored, so that test is skipped on a fresh clone). The importer's decisions (what to skip, which catalog
answer stops the run) are tested with stubs.
"""
import asyncio
import copy
import json
import shutil
import socket
import subprocess
import sys
from argparse import Namespace
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'demo'))

import import_demo as imp  # noqa: E402
import manifest as mf  # noqa: E402
import planner as pl  # noqa: E402

TREE = mf.Tree()


@pytest.fixture
def raw():
    return json.loads(mf.SAMPLE_MANIFEST.read_text(encoding='utf-8'))


def build(raw_dict) -> mf.Manifest:
    return mf.Manifest.model_validate(raw_dict)


def problems(raw_dict, **kw) -> list[str]:
    return mf.check(build(raw_dict), tree=TREE, check_files=False, **kw)


# --- the sample and the real manifest ---------------------------------------------------------------------------

def test_sample_manifest_is_valid_and_its_photos_match():
    m, errs = mf.load(mf.SAMPLE_MANIFEST)
    assert errs == []
    assert mf.check(m, manifest_path=mf.SAMPLE_MANIFEST) == []
    assert {j.state for j in m.jobs} == {'done', 'needs_review', 'failed'}     # every final state is shown
    assert {j.mode for j in m.jobs} == {'single', 'group'}


def test_real_manifest_passes_the_same_checks():
    if not mf.REAL_MANIFEST.exists():
        pytest.skip('scripts/demo/collection.json does not exist (it is gitignored)')
    m, errs = mf.load(mf.REAL_MANIFEST)
    assert errs == []
    assert mf.check(m, manifest_path=mf.REAL_MANIFEST) == []


def test_real_manifest_and_private_files_are_gitignored():
    if not shutil.which('git'):
        pytest.skip('git is not installed')
    def ignored(path):
        return subprocess.run(['git', 'check-ignore', '-q', path], cwd=ROOT).returncode == 0
    for path in ('scripts/demo/collection.json', 'demo-photos/a.jpg', 'demo-data/cards.json',
                 '.demo-user.local.json', '.demo-user.cloud.json'):
        assert ignored(path), f'{path} must be gitignored: the repo is public'
    assert not ignored('scripts/demo/sample_collection.json')
    assert not ignored('scripts/demo/sample/images/sample-mug.jpg')


# --- what the validator refuses ---------------------------------------------------------------------------------

def test_category_must_be_in_the_tree(raw):
    raw['items'][0]['category'] = 'Home Decor > Gnomes'
    assert any('not in category_tree.json' in p for p in problems(raw))
    raw['items'][0]['category'] = 'Decorative objects'          # a child without its parent
    assert any('not in category_tree.json' in p for p in problems(raw))


def test_attribute_keys_belong_to_the_category(raw):
    raw['items'][0]['attributes'] = {'material': 'tin', 'scent': 'rose'}     # scent is a candle's field
    assert any('"scent" is not a field of Home Decor > Decorative objects' in p for p in problems(raw))
    raw['items'][0]['attributes'] = {'dimensions': '4 in'}                     # inherited fields count
    assert problems(raw) == []


def test_pick_list_values_must_be_options_and_types_must_fit(raw):
    ghibli = next(i for i in raw['items'] if i['key'] == 'ghibli-disc')
    ghibli['attributes']['format'] = 'Betamax'
    assert any('"Betamax" is not one of its options' in p for p in problems(raw))
    ghibli['attributes'] = {'disc_count': 'two'}
    assert any('disc_count' in p and 'number' in p for p in problems(raw))
    ghibli['attributes'] = {'kind': True}
    assert problems(raw)


def test_dates_must_be_on_or_before_today(raw):
    tomorrow = (mf.today_denver() + timedelta(days=1)).isoformat()
    raw['items'][0]['acquired_on'] = tomorrow
    assert any('after today' in p for p in problems(raw))
    raw['items'][0]['acquired_on'] = mf.today_denver().isoformat()
    assert problems(raw) == []
    raw['occasions'][0]['occurred_on'] = tomorrow
    assert any('occasion "winter-gifts"' in p for p in problems(raw))


def test_cards_must_pass_the_workers_schema(raw):
    job = next(j for j in raw['jobs'] if j['key'] == 'job-game')
    job['card']['category'] = 'Video Games > Gizmos'
    assert any('job "job-game"' in p and 'schema' in p for p in problems(raw))
    job['card']['category'] = 'Video Games > Games'
    del job['card']['confidence']
    assert any('schema' in p for p in problems(raw))
    job['card']['confidence'] = 'high'
    job['prompt_version'] = 1
    assert any('record it again' in p for p in problems(raw))
    shelf = next(j for j in raw['jobs'] if j['key'] == 'job-shelf')
    shelf['card']['items'][0]['kind'] = 'spaceship'
    assert any('job "job-shelf"' in p for p in problems(raw))


def test_unknown_fields_and_wrong_states_are_refused(raw):
    raw['items'][0]['demo_detail'] = True        # no invented-detail tags: unknown keys are errors
    with pytest.raises(Exception):
        build(raw)
    raw['items'][0].pop('demo_detail')
    next(j for j in raw['jobs'] if j['key'] == 'job-mug')['state'] = 'queued'     # never queued
    with pytest.raises(Exception):
        build(raw)


def test_keys_references_barcodes_and_catalog_refs(raw):
    raw['items'][1]['key'] = raw['items'][0]['key']
    assert any('already used' in p for p in problems(raw))
    raw['items'][1]['key'] = 'trilogy'
    raw['items'][1]['occasion'] = 'nowhere'
    raw['items'][1]['giver'] = 'nobody'
    ps = problems(raw)
    assert any('occasion "nowhere"' in p for p in ps) and any('giver "nobody"' in p for p in ps)
    raw['items'][1]['occasion'], raw['items'][1]['giver'] = 'winter-gifts', 'aunt'
    raw['items'][1]['release']['barcode']['code'] = '883929704737'                 # wrong check digit
    assert any('barcode' in p for p in problems(raw))
    raw['items'][1]['release']['barcode']['code'] = '883929704736'
    raw['items'][2]['release']['work']['ref'] = 'tmdb_movie:abc def'
    assert any('not a catalog reference' in p for p in problems(raw))


def test_external_ids_carry_a_title_and_year(raw):
    del raw['items'][2]['release']['work']['year']
    with pytest.raises(Exception):
        build(raw)
    del raw['items'][1]['release']['barcode']['title']
    with pytest.raises(Exception):
        build(raw)


def test_a_barcode_release_keeps_its_catalog_title(raw):
    raw['items'][1]['release']['format'] = 'Blu-ray'
    with pytest.raises(Exception):
        build(raw)


def test_photo_hash_mismatch_and_reuse_are_caught(raw, tmp_path):
    m = build(raw)
    path = tmp_path / 'm.json'
    path.write_text(json.dumps(raw), encoding='utf-8')
    (tmp_path / 'sample').mkdir()
    shutil.copytree(ROOT / 'scripts' / 'demo' / 'sample' / 'images', tmp_path / 'sample' / 'images')
    assert mf.check(m, manifest_path=path, tree=TREE) == []
    (tmp_path / 'sample' / 'images' / 'sample-tin.jpg').write_bytes(b'changed')
    assert any('does not match its sha256' in p for p in mf.check(m, manifest_path=path, tree=TREE))
    (tmp_path / 'sample' / 'images' / 'sample-mug.jpg').unlink()
    assert any('does not exist' in p for p in mf.check(m, manifest_path=path, tree=TREE))
    raw['jobs'][1]['photo'] = raw['jobs'][0]['photos'][1]      # the back of the game's stack, again on the mug
    assert any('same hash' in p for p in problems(raw))


def test_the_daily_limits_are_respected(raw):
    job = raw['jobs'][0]
    raw['jobs'] = [{**copy.deepcopy(job), 'key': f'j{n}', 'items': [{**job['items'][0], 'key': f'i{n}'}],
                    'photos': [{'file': 'x.jpg', 'sha256': f'{n:064x}'}]} for n in range(mf.INTAKE_DAILY_CAP + 1)]
    assert any('intake cap' in p for p in problems(raw))
    # The cap counts photos: 101 stacks of 2 are 202 photos.
    raw['jobs'] = [{**j, 'photos': [*j['photos'], {'file': 'y.jpg', 'sha256': f'{n + 10_000:064x}'}]}
                   for n, j in enumerate(raw['jobs'][:101])]
    assert any('202 job photos' in p for p in problems(raw))


# --- planning: add only, and repeatable ---------------------------------------------------------------------------

def test_an_empty_account_gets_everything(raw):
    m = build(raw)
    p = pl.plan(m, pl.Existing())
    assert p.problems == []
    assert {(s.kind, s.action) for s in p.steps} == {('person', 'add'), ('occasion', 'add'), ('item', 'add'), ('job', 'add')}
    assert len(p.steps) == 1 + 3 + 5 + 4
    assert sorted(p.barcodes) == ['883929704736'] and len(set(p.work_refs)) == 2


def everything_there(m) -> pl.Existing:
    ex = pl.Existing()
    ex.people = {pl.norm(x.name) for x in m.people}
    ex.occasions = {pl.norm(o.name) for o in m.occasions}
    ex.items = Counter((pl.norm(i.name), i.category) for i in m.all_items())
    ex.jobs = {j.key: 'done' if j.state == 'done' else j.state for j in m.jobs}
    return ex


def test_a_second_run_adds_nothing(raw):
    m = build(raw)
    p = pl.plan(m, everything_there(m))
    assert all(s.action == 'skip' for s in p.steps) and p.problems == []
    assert p.barcodes == [] and p.work_refs == []       # no catalog is asked for what is already there


def test_only_what_is_missing_is_added_and_names_match_loosely(raw):
    m = build(raw)
    ex = everything_there(m)
    ex.items[(pl.norm('hand-painted tin'), 'Home Decor > Decorative objects')] -= 1
    ex.people = {pl.norm('  SAMPLE   aunt ')}
    p = pl.plan(m, ex)
    assert [(s.kind, s.key) for s in p.steps if s.action == 'add'] == [('item', 'tin')]


def test_an_item_the_account_already_has_is_not_taken_over(raw):
    """An item Ethan made by hand with the same name and category stays his: the importer adds nothing beside it."""
    m = build(raw)
    ex = pl.Existing()
    ex.items[(pl.norm('The Hobbit'), "Books > Children's books")] = 1
    p = pl.plan(m, ex)
    hobbit = next(s for s in p.steps if s.key == 'hobbit')
    assert hobbit.action == 'skip' and 'already there' in hobbit.why


def test_two_copies_need_two_existing_items(raw):
    raw['items'].append({**copy.deepcopy(raw['items'][0]), 'key': 'tin-2', 'photos': []})
    m = build(raw)
    ex = pl.Existing()
    ex.items[(pl.norm('Hand-painted tin'), 'Home Decor > Decorative objects')] = 1
    acts = {s.key: s.action for s in pl.plan(m, ex).steps if s.kind == 'item'}
    assert sorted(v for k, v in acts.items() if k in ('tin', 'tin-2')) == ['add', 'skip']
    ex.items[(pl.norm('Hand-painted tin'), 'Home Decor > Decorative objects')] = 2
    acts = {s.key: s.action for s in pl.plan(m, ex).steps if s.kind == 'item'}
    assert acts['tin'] == acts['tin-2'] == 'skip'


def test_a_job_left_waiting_is_finished_not_repeated(raw):
    m = build(raw)
    ex = pl.Existing()
    ex.jobs = {'job-game': 'needs_review', 'job-shelf': 'discarded'}
    steps = {s.key: s for s in pl.plan(m, ex).steps}
    assert steps['job-game'].action == 'resume'
    assert steps['job-shelf'].action == 'skip'        # discarded: the owner's choice stands
    assert steps['job-mug'].action == 'add'


def test_half_present_job_items_are_a_question_not_a_guess(raw):
    m = build(raw)
    ex = pl.Existing()
    ex.items[(pl.norm('Garden Puzzle'), 'Games & Puzzles > Puzzles')] = 1
    p = pl.plan(m, ex)
    assert any('job "job-shelf"' in x and 'will not guess' in x for x in p.problems)
    assert next(s for s in p.steps if s.key == 'job-shelf').action == 'skip'


def test_the_intake_cap_counts_the_last_day(raw):
    m = build(raw)
    # The sample's four jobs send five photos (the game is a stack of two): a stack counts each photo.
    p = pl.plan(m, pl.Existing(intake_used_today=196))
    assert any('5 new intake photos' in x and 'over the cap' in x for x in p.problems)
    assert pl.plan(m, pl.Existing(intake_used_today=195)).problems == []


def test_items_go_in_oldest_first(raw):
    """Undated first (not new), then by date (an occasion's date counts), the manifest's order breaking ties."""
    order = [u.key for u in pl.order_units(build(raw))]
    assert order == ['job-mug', 'job-broken', 'hobbit', 'plain-keepsake', 'trilogy', 'ghibli-disc', 'job-game', 'tin',
                     'job-shelf']


# --- the catalog checks and the shared rows ---------------------------------------------------------------------

class Rows:
    """A stand-in for the user's database handle: answers selects from canned rows."""
    def __init__(self, **tables):
        self.tables, self.asked = tables, []

    async def select(self, table, params=None):
        self.asked.append((table, params))
        rows = self.tables.get(table, [])
        return rows(params) if callable(rows) else rows


class StubImporter(imp.Importer):
    def __init__(self, raw_dict, answers=None, rows=None):
        super().__init__(http=None, api=None, settings=None, manifest=build(raw_dict), manifest_path=mf.SAMPLE_MANIFEST,
                         pacer=Pacing(), email='x', password='x')
        self.answers, self.requests, self.rows_ = answers or {}, [], rows or Rows()

    async def call(self, method, path, **kw):
        self.requests.append((method, path, kw.get('json')))
        answer = self.answers[(method, path)]
        return answer(kw.get('json')) if callable(answer) else answer

    async def rest(self):
        return self.rows_

    def service(self):
        return None


class Pacing:
    def __init__(self):
        self.waits = 0

    async def before(self):
        self.waits += 1

    def used(self):
        pass


def run(coro):
    return asyncio.run(coro)


def stub_catalog(monkeypatch, fact=None, error=None):
    import app.catalog as catalog

    class FakeCatalog:
        def __init__(self, *a, **k):
            pass

        async def work(self, ref):
            if error:
                raise error
            return fact if 'title' in fact else fact[ref]      # one fact for every ref, or a dict by ref

    monkeypatch.setattr(catalog, 'Catalog', FakeCatalog)


WORK = mf.WorkRef(ref='tmdb_movie:129', title='Spirited Away', year=2001)


def test_a_catalog_work_must_match_its_title_and_year(raw, monkeypatch):
    s = StubImporter(raw)
    stub_catalog(monkeypatch, {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'})
    assert run(s.verify_work(WORK))['year'] == 2001
    stub_catalog(monkeypatch, {'title': 'spirited away!', 'year': 2001, 'kind': 'movie'})      # case and punctuation are fine
    assert run(s.verify_work(WORK))
    stub_catalog(monkeypatch, {'title': 'Spirited Away', 'year': 2002, 'kind': 'movie'})
    with pytest.raises(imp.StopRun, match='expects "Spirited Away" \\(2001\\)'):
        run(s.verify_work(WORK))
    stub_catalog(monkeypatch, {'title': 'Princess Mononoke', 'year': 2001, 'kind': 'movie'})
    with pytest.raises(imp.StopRun):
        run(s.verify_work(WORK))
    stub_catalog(monkeypatch, {'title': 'Spirited Away', 'year': None, 'kind': 'movie'})
    with pytest.raises(imp.StopRun):
        run(s.verify_work(WORK))


def test_a_catalog_that_cannot_be_asked_stops_the_run_without_a_guess(raw, monkeypatch):
    from app.catalog import Unavailable
    s = StubImporter(raw)
    stub_catalog(monkeypatch, error=Unavailable('busy'))
    with pytest.raises(imp.StopRun, match='run again later'):
        run(s.verify_work(WORK))
    stub_catalog(monkeypatch, error=LookupError('That catalog entry no longer exists'))
    with pytest.raises(imp.StopRun, match='no longer exists'):
        run(s.verify_work(WORK))


def release_ref(raw_dict, key='trilogy'):
    return build(raw_dict).all_items()[[i.key for i in build(raw_dict).all_items()].index(key)].release


def found(title='The Lord of the Rings: Motion Picture Trilogy (Extended & Theatrical)(4K/UHD)', year=None, work=None,
          source='upcitemdb'):
    return {'status': 'found', 'source': source, 'message': None,
            'release': {'id': 'rel-1', 'title': title, 'release_year': year, 'work': work}}


def test_a_barcode_title_must_be_inside_the_catalogs(raw):
    ref = release_ref(raw)
    ok = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found()})
    assert run(ok._barcode_release(ref)) == 'rel-1'
    other = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found(title='Dragon Ball Z: Seasons 1-9 Collection')})
    with pytest.raises(imp.StopRun, match='expects a title'):
        run(other._barcode_release(ref))


def test_a_barcode_the_catalog_does_not_know_is_not_guessed(raw):
    ref = release_ref(raw)
    for status in ('not_found', 'unavailable'):
        s = StubImporter(raw, {('POST', '/api/barcodes/lookup'): {'status': status, 'source': None, 'release': None,
                                                                  'message': 'busy'}})
        with pytest.raises(imp.StopRun, match=status):
            run(s._barcode_release(ref))


def test_upc_lookups_are_paced_only_when_they_may_go_out(raw):
    ref = release_ref(raw)
    new = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found()}, Rows(releases=[]))
    run(new._barcode_release(ref))
    assert new.pacer.waits == 1
    known = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found(source='releases')}, Rows(releases=[{'id': 'rel-1'}]))
    run(known._barcode_release(ref))
    assert known.pacer.waits == 0


def test_a_barcode_release_with_another_work_is_not_relinked(raw, monkeypatch):
    stub_catalog(monkeypatch, {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'})
    raw['items'][1]['release']['work'] = {'ref': 'tmdb_movie:129', 'title': 'Spirited Away', 'year': 2001}
    ref = release_ref(raw)
    other = {'id': 'w', 'title': 'Princess Mononoke', 'catalog_ref': 'tmdb_movie:128'}
    s = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found(work=other)})
    with pytest.raises(imp.StopRun, match='already linked'):
        run(s._barcode_release(ref))
    free = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found(), ('POST', '/api/releases/rel-1/work'): {'linked': True}})
    assert run(free._barcode_release(ref)) == 'rel-1'
    assert ('POST', '/api/releases/rel-1/work', {'ref': 'tmdb_movie:129'}) in free.requests


def links_to(*releases, others=None, refs=('tmdb_movie:129',)):
    """release_works as the database answers it: one query for the first work's releases, one listing each release's
    works in order (`refs` on each release, then `others`: {release id: how many more works it has})."""
    others = others or {}

    def answer(params):
        if 'work_id' in params:
            return [{'release_id': r['id'], 'releases': r} for r in releases]
        rows = [{'release_id': r['id'], 'position': n, 'works': {'catalog_ref': ref}}
                for r in releases for n, ref in enumerate(refs, 1)]
        return rows + [{'release_id': rid, 'position': 90 + k, 'works': {'catalog_ref': f'tmdb_movie:{9000 + k}'}}
                       for rid, n in others.items() for k in range(n)]
    return answer


def mine(id='mine', title='Spirited Away', format='Blu-ray', edition=None, barcode=None):
    return {'id': id, 'title': title, 'format': format, 'edition': edition, 'barcode': barcode}


CREATED = {'status': 'created', 'release': {'id': 'new'}, 'similar': []}


def work_release(raw, rows, answers=None, ref=None, monkeypatch=None):
    stub_catalog(monkeypatch, {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'})
    s = StubImporter(raw, answers if answers is not None else {('POST', '/api/releases'): CREATED}, rows)
    return s, run(s._work_release(ref or release_ref(raw, 'ghibli-disc'), 'Spirited Away'))


def test_a_rerun_finds_the_release_it_made_itself(raw, monkeypatch):
    rows = Rows(works=[{'id': 'w1'}], release_works=links_to(mine()))
    s, got = work_release(raw, rows, monkeypatch=monkeypatch)
    assert got == 'mine' and s.requests == []           # nothing sent to POST /api/releases: no new shared row


def test_only_its_own_kind_of_release_is_reused(raw, monkeypatch):
    """Not someone's barcode product, a box set, another title, or another format: those go to POST /api/releases."""
    cases = {
        'a barcode product with empty format and edition': (links_to(mine(format=None, barcode='0883929704736')), None),
        'a barcode product that happens to say Blu-ray': (links_to(mine(barcode='0883929704736')), None),
        'a box set (the release has two works)': (links_to(mine(), others={'mine': 1}), None),
        'another title (one a user declined, say)': (links_to(mine(title='Spirited Away Collector Steelbook')), None),
        'another format': (links_to(mine(format='DVD')), None),
        'another edition': (links_to(mine(edition='Steelbook')), None),
    }
    for why, (links, _) in cases.items():
        rows = Rows(works=[{'id': 'w1'}], release_works=links)
        s, got = work_release(raw, rows, monkeypatch=monkeypatch)
        assert got == 'new' and ('POST', '/api/releases') in [r[:2] for r in s.requests], why


def test_a_near_release_that_is_not_ours_is_the_question_not_a_reuse(raw, monkeypatch):
    similar = {'status': 'similar', 'release': None, 'similar': [{'id': 's1', 'title': 'Spirited Away (Barcode)', 'format': 'Blu-ray'}]}
    rows = Rows(works=[{'id': 'w1'}], release_works=links_to(mine(id='s1', format=None, barcode='0883929704736')))
    with pytest.raises(imp.StopRun, match='question for you'):
        work_release(raw, rows, {('POST', '/api/releases'): similar}, monkeypatch=monkeypatch)


def test_a_similar_release_is_a_question_unless_declined_in_the_manifest(raw, monkeypatch):
    stub_catalog(monkeypatch, {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'})
    ref = release_ref(raw, 'ghibli-disc')
    similar = {'status': 'similar', 'release': None, 'similar': [{'id': 's1', 'title': 'Spirited Away Steelbook', 'format': 'Blu-ray'}]}
    s = StubImporter(raw, {('POST', '/api/releases'): similar})
    with pytest.raises(imp.StopRun, match='question for you'):
        run(s._work_release(ref, 'Spirited Away'))
    decline = ref.model_copy(update={'if_similar': 'decline'})
    sent = []

    def answer(body):
        sent.append(body)
        return similar if not body.get('declined') else {'status': 'created', 'release': {'id': 'mine'}, 'similar': []}
    s2 = StubImporter(raw, {('POST', '/api/releases'): answer})
    assert run(s2._work_release(decline, 'Spirited Away')) == 'mine'
    assert sent[1]['declined'] == ['s1']
    unavailable = {'status': 'unavailable', 'release': None, 'similar': [], 'message': 'cap reached'}
    s3 = StubImporter(raw, {('POST', '/api/releases'): unavailable})
    with pytest.raises(imp.StopRun, match='could not run'):
        run(s3._work_release(ref, 'Spirited Away'))


# --- F5: a box set lists its films ---------------------------------------------------------------------------------

LOTR_FILMS = [{'ref': f'tmdb_movie:{i}', 'title': f'The Lord of the Rings: {t}', 'year': y}
              for i, t, y in ((120, 'The Fellowship of the Ring', 2001), (121, 'The Two Towers', 2002),
                              (122, 'The Return of the King', 2003))]
LOTR_REFS = [f['ref'] for f in LOTR_FILMS]


def stub_films(monkeypatch):
    stub_catalog(monkeypatch, {f['ref']: {**f, 'kind': 'movie'} for f in LOTR_FILMS})


def test_a_set_lists_several_works_each_checked(raw):
    raw['items'][1]['release']['works'] = LOTR_FILMS
    assert problems(raw) == []
    assert release_ref(raw).all_works()[2].title.endswith('Return of the King')
    p = pl.plan(build(raw), pl.Existing())
    assert set(LOTR_REFS) <= set(p.work_refs)
    bad = json.loads(json.dumps(raw))
    bad['items'][1]['release']['works'][1]['ref'] = 'tmdb_collection:119'      # the films, never the collection
    assert any('tmdb_collection:119' in e for e in problems(bad))
    for broken in ([LOTR_FILMS[0]], [LOTR_FILMS[0], LOTR_FILMS[0]]):          # one film is `work`; twice is a mistake
        raw['items'][1]['release']['works'] = broken
        with pytest.raises(ValidationError):
            build(raw)
    raw['items'][1]['release']['works'] = LOTR_FILMS
    raw['items'][1]['release']['work'] = LOTR_FILMS[0]
    with pytest.raises(ValidationError, match='not both'):
        build(raw)


def test_a_barcode_set_is_linked_to_all_its_films_once(raw, monkeypatch):
    stub_films(monkeypatch)
    raw['items'][1]['release']['works'] = LOTR_FILMS
    ref = release_ref(raw)
    free = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found(), ('POST', '/api/releases/rel-1/work'): {'linked': True}})
    assert run(free._barcode_release(ref)) == 'rel-1'
    assert ('POST', '/api/releases/rel-1/work', {'refs': LOTR_REFS}) in free.requests
    linked = found()
    linked['release']['works'] = [{'title': f['title'], 'catalog_ref': f['ref']} for f in LOTR_FILMS]
    again = StubImporter(raw, {('POST', '/api/barcodes/lookup'): linked})
    assert run(again._barcode_release(ref)) == 'rel-1' and again.requests[-1][1] == '/api/barcodes/lookup'
    other = found()
    other['release']['works'] = [{'title': 'Fellowship', 'catalog_ref': 'tmdb_movie:120'}]
    with pytest.raises(imp.StopRun, match='already linked'):
        run(StubImporter(raw, {('POST', '/api/barcodes/lookup'): other})._barcode_release(ref))


def test_a_set_without_a_barcode_is_made_once_and_found_on_a_rerun(raw, monkeypatch):
    stub_films(monkeypatch)
    raw['items'][2]['release'] = {'works': LOTR_FILMS, 'title': 'LOTR trilogy', 'format': '4K UHD'}
    ref = release_ref(raw, 'ghibli-disc')
    s = StubImporter(raw, {('POST', '/api/releases'): CREATED}, Rows())
    assert run(s._work_release(ref, 'LOTR trilogy')) == 'new'
    assert s.requests == [('POST', '/api/releases', {'title': 'LOTR trilogy', 'format': '4K UHD', 'work': {'refs': LOTR_REFS}})]
    mine_set = mine(title='LOTR trilogy', format='4K UHD')
    rerun = StubImporter(raw, {}, Rows(works=[{'id': 'w1'}], release_works=links_to(mine_set, refs=LOTR_REFS)))
    assert run(rerun._work_release(ref, 'LOTR trilogy')) == 'mine' and rerun.requests == []
    for refs in (LOTR_REFS[:2], LOTR_REFS[::-1]):                         # fewer films, or another order: not this set
        other = StubImporter(raw, {('POST', '/api/releases'): CREATED}, Rows(works=[{'id': 'w1'}],
                                                                             release_works=links_to(mine_set, refs=refs)))
        assert run(other._work_release(ref, 'LOTR trilogy')) == 'new'


def test_nothing_shared_is_made_from_an_item_without_a_catalog_fact(raw):
    plain = next(i for i in build(raw).all_items() if i.key == 'plain-keepsake')
    s = StubImporter(raw)
    assert run(s.release_for(plain)) is None and s.requests == []


# --- safety ---------------------------------------------------------------------------------------------------

class S:
    def __init__(self, url):
        self.supabase_url = url

    @property
    def supabase_is_local(self):
        return self.supabase_url.startswith(('http://127.0.0.1', 'http://localhost'))


def args(**kw):
    return Namespace(**{'allow_remote': False, 'fake_catalogs': False, 'fake_embeddings': False, **kw})


def test_only_a_local_target_is_used_by_default(capsys):
    assert imp.check_target(S('http://127.0.0.1:54321'), args()) is None
    assert 'local' in capsys.readouterr().out
    why = imp.check_target(S('https://abc.supabase.co'), args())
    assert why and 'not a local database' in why
    assert 'abc.supabase.co' in capsys.readouterr().out          # it says where it points


def test_a_remote_target_needs_the_flag_and_the_typed_host():
    remote = S('https://abc.supabase.co')
    typed = lambda text: 'abc.supabase.co'    # noqa: E731
    assert imp.check_target(remote, args(allow_remote=True), ask=typed) is None
    assert imp.check_target(remote, args(allow_remote=True), ask=lambda t: 'yes') is not None
    assert imp.check_target(remote, args(allow_remote=True), ask=lambda t: '') is not None
    assert imp.check_target(remote, args(), ask=typed) is not None          # typing is not enough without the flag


def test_the_fakes_never_reach_a_remote_target():
    remote = S('https://abc.supabase.co')
    for flag in ('fake_catalogs', 'fake_embeddings'):
        why = imp.check_target(remote, args(allow_remote=True, **{flag: True}), ask=lambda t: 'abc.supabase.co')
        assert why and 'local' in why


def test_an_offline_dry_run_touches_no_network_and_no_app(monkeypatch, capsys):
    def no_network(*a, **k):
        raise AssertionError('a dry run must not open a connection')
    monkeypatch.setattr(socket.socket, 'connect', no_network)
    monkeypatch.setattr(imp, 'run', no_network)
    code = imp.main([str(mf.SAMPLE_MANIFEST), '--dry-run'])
    out = capsys.readouterr().out
    assert code == 0 and 'nothing written' in out and 'ADD' in out and 'valid' in out


def test_a_bad_manifest_stops_before_any_sign_in(raw, tmp_path, monkeypatch, capsys):
    raw['items'][0]['acquired_on'] = (date.today() + timedelta(days=3)).isoformat()
    path = tmp_path / 'bad.json'
    path.write_text(json.dumps(raw), encoding='utf-8')
    monkeypatch.setattr(imp, 'run', lambda *a: (_ for _ in ()).throw(AssertionError('must not sign in')))
    assert imp.main([str(path)]) == 2
    assert 'not ready to import' in capsys.readouterr().out


def test_read_account_needs_dry_run(capsys):
    assert imp.main([str(mf.SAMPLE_MANIFEST), '--read-account']) == 2


# --- D1 review: planner ------------------------------------------------------------------------------------------

def test_a_skipped_done_job_keeps_its_items_so_a_hand_made_twin_is_added(raw):
    """After a partial run the job's item is in the account; a hand-made item of the same name and category is another
    item, not that one, whichever comes first in the order."""
    twin = {**copy.deepcopy(raw['items'][0]), 'key': 'platformer-by-hand', 'name': 'Sample Platformer',
            'category': 'Video Games > Games', 'photos': [], 'attributes': {}}
    for acquired in ('2020-01-01', '2025-12-01'):          # before and after the job (2024-12-25) in the order
        twin['acquired_on'] = acquired
        r = copy.deepcopy(raw)
        r['items'].append(twin)
        m = build(r)
        ex = pl.Existing()
        ex.jobs = {'job-game': 'done'}
        ex.items[(pl.norm('Sample Platformer'), 'Video Games > Games')] = 1
        steps = {s.key: s.action for s in pl.plan(m, ex).steps}
        assert steps['job-game'] == 'skip' and steps['platformer-by-hand'] == 'add'
        ex.items[(pl.norm('Sample Platformer'), 'Video Games > Games')] = 2      # now both exist
        assert {s.key: s.action for s in pl.plan(m, ex).steps}['platformer-by-hand'] == 'skip'


def test_an_item_left_without_its_photos_is_a_problem_not_a_skip(raw):
    m = build(raw)
    ex = everything_there(m)
    tin = (pl.norm('Hand-painted tin'), 'Home Decor > Decorative objects')
    ex.item_photos = {tin: [0]}
    p = pl.plan(m, ex)
    assert any('item "tin"' in x and '0 photo(s)' in x and 'will not guess' in x for x in p.problems)
    ex.item_photos = {tin: [1]}
    assert pl.plan(m, ex).problems == []
    ex.item_photos = {}                                    # unknown (an offline plan): nothing to say
    assert pl.plan(m, ex).problems == []


def test_a_job_left_without_its_photo_is_a_problem(raw):
    m = build(raw)
    ex = everything_there(m)
    ex.job_photos = {'job-mug': 0}
    p = pl.plan(m, ex)
    assert any('job "job-mug"' in x and '0 of its 1 photo(s)' in x for x in p.problems)
    ex.job_photos = {'job-mug': 1, 'job-broken': 1}
    assert pl.plan(m, ex).problems == []


def test_a_stack_left_with_some_of_its_photos_is_a_problem(raw):
    m = build(raw)
    ex = everything_there(m)
    ex.jobs['job-game'] = 'needs_review'          # imported, not yet confirmed
    ex.job_photos = {'job-game': 1}
    p = pl.plan(m, ex)
    assert any('job "job-game"' in x and '1 of its 2 photo(s)' in x for x in p.problems)
    ex.job_photos = {'job-game': 2}
    assert pl.plan(m, ex).problems == []


# --- P1: a job's photos[] (a stack of one item) --------------------------------------------------------------------

def test_a_job_lists_its_photos_in_order_and_the_old_photo_still_reads(raw):
    m = build(raw)
    game = next(j for j in m.jobs if j.key == 'job-game')
    assert [p.file for p in game.photos] == ['sample-game.jpg', 'sample-game-back.jpg']
    mug = next(j for j in m.jobs if j.key == 'job-mug')        # written with the older single `photo`
    assert [p.file for p in mug.photos] == ['sample-mug.jpg'] and mug.photo is None


@pytest.mark.parametrize('change,why', [
    (lambda j: j.update(photo=j['photos'][0]), 'not both'),
    (lambda j: j.update(photos=[]), 'needs its photos'),
    (lambda j: j.update(photos=[{'file': f'{n}.jpg', 'sha256': f'{n:064x}'} for n in range(5)]), 'at most 4'),
    (lambda j: j.update(mode='group'), 'group photo is one photo'),
])
def test_bad_job_photos_are_refused(raw, change, why):
    change(raw['jobs'][0])
    with pytest.raises(ValueError, match=why):
        build(raw)


def test_a_stack_is_uploaded_and_linked_in_order(raw, monkeypatch):
    class Svc:
        def __init__(self):
            self.rows = []

        async def insert(self, table, row):
            self.rows.append((table, row))

    class Db:
        def __init__(self):
            self.updates = []

        async def update(self, table, params, values):
            self.updates.append((params['id'], values))

    s = StubImporter(raw, {('POST', '/api/intake/jobs/J/confirm'): {'items': [{}]}})
    s.cat_ids = {p: 'c' for p in TREE.fields}
    s.occasion_ids = {'winter-gifts': 'o1'}
    svc, db = Svc(), Db()
    s.service = lambda: svc
    s.rows_ = db
    sent = []

    async def upload(ref, item_id):
        sent.append(ref.file)
        return {'id': f'p{len(sent)}'}
    s.upload = upload

    async def no_release(e):
        return None
    s.release_for = no_release
    game = next(j for j in s.m.jobs if j.key == 'job-game')
    monkeypatch.setattr(imp.uuid, 'uuid4', lambda: 'J')
    run(s.add_job(game, TREE))
    assert sent == ['sample-game.jpg', 'sample-game-back.jpg']
    assert svc.rows[0][1]['photo_count'] == 2
    assert db.updates == [('eq.p1', {'intake_job_id': 'J', 'position': 0}), ('eq.p2', {'intake_job_id': 'J', 'position': 1})]
    assert ('POST', '/api/intake/jobs/J/confirm') in [r[:2] for r in s.requests]


# --- D1 review: nothing private is written before the checks pass -----------------------------------------------

BOTH_WORKS = {'tmdb_movie:129': {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'},
              'ol_work:OL27482W': {'title': 'The Hobbit', 'year': 1937, 'kind': 'book'}}


def preflight(raw, monkeypatch, cat_missing=(), answers=None, rows=None, fact=None):
    stub_catalog(monkeypatch, fact or BOTH_WORKS)
    s = StubImporter(raw, answers or {}, rows)
    s.cat_ids = {p: f'cat-{n}' for n, p in enumerate(TREE.fields) if p not in cat_missing}
    return s, pl.plan(s.m, pl.Existing())


def test_a_category_missing_from_the_database_stops_before_any_write(raw, monkeypatch):
    for missing in ('Home Decor > Decorative objects',        # a hand-made item's category
                    'Kitchen > Drinkware',                    # a single card's category
                    'Games & Puzzles > Puzzles'):             # a done job's item
        s, plan = preflight(raw, monkeypatch, cat_missing=(missing,))
        with pytest.raises(imp.StopRun, match=missing):
            run(s.preflight(plan))
        assert s.requests == [] and s.rows_.asked == []


def test_a_card_category_missing_stops_add_job_before_the_photo_upload(raw, monkeypatch):
    s, _ = preflight(raw, monkeypatch, cat_missing=('Kitchen > Drinkware',))

    async def upload(*a):
        raise AssertionError('the photo must not be uploaded first')
    s.upload = upload
    job = next(j for j in s.m.jobs if j.key == 'job-mug')
    with pytest.raises(imp.StopRun, match='not in this database'):
        run(s.add_job(job, TREE))


def test_a_wrong_barcode_stops_in_preflight_before_any_private_row(raw, monkeypatch):
    wrong = found(title='Dragon Ball Z: Seasons 1-9 Collection')
    s, plan = preflight(raw, monkeypatch, answers={('POST', '/api/barcodes/lookup'): wrong}, rows=Rows(releases=[]))
    with pytest.raises(imp.StopRun, match='expects a title'):
        run(s.preflight(plan))
    assert [r[:2] for r in s.requests] == [('POST', '/api/barcodes/lookup')]      # nothing else was sent
    # a good barcode is looked up once and remembered for the item that needs it
    good = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found()}, Rows(releases=[]))
    good.cat_ids = s.cat_ids
    stub_catalog(monkeypatch, BOTH_WORKS)
    run(good.preflight(plan))
    run(good._barcode_release(release_ref(raw)))
    assert len([r for r in good.requests if r[1] == '/api/barcodes/lookup']) == 1


def test_works_are_checked_in_preflight_too(raw, monkeypatch):
    s, plan = preflight(raw, monkeypatch, fact={**BOTH_WORKS, 'tmdb_movie:129': {'title': 'Spirited Away', 'year': 1999, 'kind': 'movie'}})
    with pytest.raises(imp.StopRun, match='expects'):
        run(s.preflight(plan))
    assert s.requests == []


def test_a_short_barcode_title_is_refused(raw):
    raw['items'][1]['release']['barcode']['title'] = 'The'
    assert any('too short' in p for p in problems(raw))
    raw['items'][1]['release']['barcode']['title'] = '!!!'
    assert any('too short' in p for p in problems(raw))
    s = StubImporter(raw, {('POST', '/api/barcodes/lookup'): found()}, Rows(releases=[]))
    with pytest.raises(imp.StopRun, match='too short'):
        run(s.lookup_barcode(mf.BarcodeRef(code='883929704736', title='The')))
    assert s.requests == []


# --- D1 review: Ctrl+C and failures leave nothing half-made -----------------------------------------------------

def test_an_interrupted_photo_upload_removes_the_half_made_item(raw):
    s = StubImporter(raw, {('POST', '/api/items'): {'id': 'i1'}, ('DELETE', '/api/items/i1'): None})
    s.cat_ids = {p: 'c' for p in TREE.fields}
    s.occasion_ids = {'thrift-trip': 'o1'}

    async def upload(ref, item_id):
        raise asyncio.CancelledError()        # what Ctrl+C becomes under asyncio.run
    s.upload = upload
    tin = next(i for i in s.m.items if i.key == 'tin')
    with pytest.raises(asyncio.CancelledError):
        run(s.add_item(tin))
    assert ('DELETE', '/api/items/i1', None) in s.requests


def test_a_failed_job_insert_or_photo_link_removes_the_job_and_the_photo(raw):
    class Svc:
        def __init__(self, fail):
            self.fail, self.deleted = fail, []

        async def insert(self, table, row):
            if self.fail == 'insert':
                raise asyncio.CancelledError()

        async def delete(self, table, params):
            self.deleted.append((table, params))

    class Db:
        async def update(self, *a):
            raise asyncio.CancelledError()

    for fail in ('insert', 'link'):
        s = StubImporter(raw, {('DELETE', '/api/photos/p1'): None})
        s.cat_ids = {p: 'c' for p in TREE.fields}
        svc = Svc(fail)
        s.service = lambda svc=svc: svc
        s.rows_ = Db()

        async def upload(ref, item_id):
            return {'id': 'p1'}
        s.upload = upload
        job = next(j for j in s.m.jobs if j.key == 'job-mug')
        assert len(job.photos) == 1
        with pytest.raises(asyncio.CancelledError):
            run(s.add_job(job, TREE))
        assert svc.deleted and svc.deleted[0][0] == 'intake_jobs'
        assert ('DELETE', '/api/photos/p1', None) in s.requests


# --- D1 review: safety ---------------------------------------------------------------------------------------

def test_local_means_exactly_localhost_not_a_prefix():
    for url in ('http://127.0.0.1:54321', 'http://localhost:54321', 'http://[::1]:54321'):
        assert imp.is_local(url), url
    for url in ('http://localhost.example.com', 'http://127.0.0.1.evil.example', 'https://abc.supabase.co',
                'http://localhostx:54321', 'not a url', ''):
        assert not imp.is_local(url), url
    why = imp.check_target(S('http://localhost.example.com:54321'), args())
    assert why and 'not a local database' in why


def test_the_fake_catalogs_also_turn_on_the_fake_embeddings():
    assert imp.parse(['--fake-catalogs']).fake_embeddings is True
    assert imp.parse([]).fake_embeddings is False


def test_a_database_or_network_error_ends_in_a_clean_stop(monkeypatch, capsys):
    import httpx
    from app.db import DbError
    for error in (DbError(503, {'message': 'Could not reach the database'}), httpx.ConnectError('down')):
        monkeypatch.setattr(imp, 'check_target', lambda *a, **k: None)
        monkeypatch.setattr(imp.getpass, 'getpass', lambda *a: 'pw')

        async def boom(self):
            raise error
        monkeypatch.setattr(imp.Importer, 'sign_in', boom)
        m, _ = mf.load(mf.SAMPLE_MANIFEST)
        assert run(imp.run(imp.parse(['--dry-run', '--read-account']), m, mf.SAMPLE_MANIFEST)) == 1
        assert 'STOPPED' in capsys.readouterr().out


def test_lists_are_read_past_the_1000_row_cap():
    class Pages:
        def __init__(self, n):
            self.n, self.asked = n, []

        async def select(self, table, params):
            self.asked.append(params)
            lo = int(params['offset'])
            return [{'id': i} for i in range(lo, min(lo + int(params['limit']), self.n))]
    db = Pages(1203)
    rows = run(imp.all_rows(db, 'people', {'select': 'id', 'order': 'id'}))
    assert len(rows) == 1203 and [p['offset'] for p in db.asked] == ['0', '500', '1000']
    assert len(run(imp.all_rows(Pages(500), 'x', {}))) == 500      # an exact page is followed by an empty one


# --- D1 review: the gitignore is an allowlist -----------------------------------------------------------------

def test_scripts_demo_ignores_everything_but_the_allowlist():
    if not shutil.which('git'):
        pytest.skip('git is not installed')

    def ignored(path):
        return subprocess.run(['git', 'check-ignore', '-q', path], cwd=ROOT).returncode == 0
    for path in ('scripts/demo/collection.local.json', 'scripts/demo/collection-cloud.json', 'scripts/demo/cards.json',
                 'scripts/demo/images/a.jpg', 'scripts/demo/recorded/x.json', 'scripts/demo/notes.txt'):
        assert ignored(path), f'{path} must be gitignored'
    tracked = subprocess.run(['git', 'ls-files', 'scripts/demo'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    for path in [*tracked, 'scripts/demo/import_demo.py', 'scripts/demo/README.md', 'scripts/demo/sample_collection.json',
                 'scripts/demo/sample/images/sample-mug.jpg']:
        assert not ignored(path), f'{path} is part of the tool and must not be ignored'


# --- G1: groups and several givers ------------------------------------------------------------------------------

def with_groups(raw):
    raw['people'] += [{'key': 'uncle', 'name': 'Sample uncle'}, {'key': 'cousin', 'name': 'Sample cousin'}]
    raw['groups'] = [{'key': 'aunts-uncles', 'name': 'Aunts and Uncles', 'members': ['aunt', 'uncle']}]
    raw['items'][0].pop('giver', None)
    raw['items'][0]['givers'] = ['aunts-uncles', 'cousin']
    raw['items'][1].pop('giver', None)
    raw['items'][1]['givers'] = [{'group': 'aunts-uncles', 'people': ['uncle']}]
    raw['items'][1]['thank_you_sent'] = True
    return raw


def test_groups_and_givers_are_checked(raw):
    raw = with_groups(raw)
    assert problems(raw) == []
    raw['groups'][0]['members'].append('nobody')
    raw['items'][0]['givers'].append('nowhere')
    raw['items'][1]['givers'][0]['group'] = 'no-group'
    ps = problems(raw)
    assert any('member "nobody"' in p for p in ps) and any('giver "nowhere"' in p for p in ps)
    assert any('group "no-group"' in p for p in ps)
    raw['items'][2]['giver'], raw['items'][2]['givers'] = 'aunt', ['cousin']        # one way or the other
    with pytest.raises(ValidationError):
        build(raw)


def test_a_group_is_added_once_and_skipped_by_name(raw):
    m = build(with_groups(raw))
    p = pl.plan(m, pl.Existing())
    kinds = [s.kind for s in p.steps]
    assert ('group', 'aunts-uncles', 'add') in {(s.kind, s.key, s.action) for s in p.steps}
    assert kinds.index('group') > max(i for i, k in enumerate(kinds) if k == 'person')   # after its people
    ex = everything_there(m)
    ex.groups = {pl.norm(' aunts AND uncles ')}
    assert all(s.action == 'skip' for s in pl.plan(m, ex).steps)


def test_givers_go_to_the_app_as_people_groups_and_some_of_a_group(raw):
    s = StubImporter(with_groups(raw))
    s.person_ids = {'aunt': 'P-aunt', 'uncle': 'P-uncle', 'cousin': 'P-cousin'}
    s.group_ids = {'aunts-uncles': 'G-1'}
    first, second, third = s.m.items[0], s.m.items[1], s.m.items[2]
    assert s.givers_payload(first) == [{'group': 'G-1'}, {'person': 'P-cousin'}]
    assert s.givers_payload(second) == [{'group': 'G-1', 'people': ['P-uncle']}]
    assert s.givers_payload(third) == ([{'person': 'P-aunt'}] if third.giver else [])    # `giver` is still one key
    s.cat_ids = {i.category: 'C' for i in s.m.items}
    s.occasion_ids = {o.key: 'O' for o in s.m.occasions}
    payload = s.item_payload(second, None)
    assert payload['givers'] == [{'group': 'G-1', 'people': ['P-uncle']}]
    assert not {'giver', 'giver_id', 'thank_you_sent'} & set(payload)


def test_a_thank_you_sent_marks_every_giver_through_the_app(raw):
    s = StubImporter(with_groups(raw), answers={('POST', '/api/thank-yous'): {'rows': []}})
    made = {'id': 'I1', 'version': 2, 'givers': [{'person': 'P-aunt'}, {'person': 'P-uncle'}]}
    run(s.mark_sent(s.m.items[1], made))
    assert s.requests == [('POST', '/api/thank-yous', {
        'rows': [{'item': 'I1', 'person': 'P-aunt', 'version': 2}, {'item': 'I1', 'person': 'P-uncle', 'version': 2}],
        'sent': True, 'sent_on': mf.today_denver().isoformat()})]
    s.requests.clear()
    run(s.mark_sent(s.m.items[0], made))           # not marked sent in the manifest: nothing
    assert s.requests == []
