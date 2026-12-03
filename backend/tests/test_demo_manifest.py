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
    raw['jobs'][1]['photo'] = raw['jobs'][0]['photo']
    assert any('same hash' in p for p in problems(raw))


def test_the_daily_limits_are_respected(raw):
    job = raw['jobs'][0]
    raw['jobs'] = [{**copy.deepcopy(job), 'key': f'j{n}', 'items': [{**job['items'][0], 'key': f'i{n}'}],
                    'photo': {'file': 'x.jpg', 'sha256': f'{n:064x}'}} for n in range(mf.INTAKE_DAILY_CAP + 1)]
    assert any('intake cap' in p for p in problems(raw))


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
    p = pl.plan(m, pl.Existing(intake_used_today=198))
    assert any('over the cap' in x for x in p.problems)
    assert pl.plan(m, pl.Existing(intake_used_today=196)).problems == []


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
        return self.tables.get(table, [])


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
            return fact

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


def test_an_existing_release_of_the_work_is_used_not_duplicated(raw, monkeypatch):
    stub_catalog(monkeypatch, {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'})
    ref = release_ref(raw, 'ghibli-disc')
    rows = Rows(works=[{'id': 'w1'}], release_works=[
        {'releases': {'id': 'dvd', 'format': 'DVD', 'edition': None}},
        {'releases': {'id': 'bluray', 'format': 'Blu-ray', 'edition': None}}])
    s = StubImporter(raw, rows=rows)
    assert run(s._work_release(ref, 'Spirited Away')) == 'bluray'
    assert s.requests == []           # nothing was sent to POST /api/releases: no new shared row
    # a different format is a different release: that one is created
    ref2 = ref.model_copy(update={'format': '4K UHD'})
    s2 = StubImporter(raw, {('POST', '/api/releases'): {'status': 'created', 'release': {'id': 'new'}, 'similar': []}}, rows)
    assert run(s2._work_release(ref2, 'Spirited Away')) == 'new'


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
