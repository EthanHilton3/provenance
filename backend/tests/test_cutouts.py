"""V4a: the cutout worker (app/cutouts.py) with the fake cutter, no model and no network, and the API around cutouts: the
Cut out switch on upload, in Edit (PATCH) and on a review card's confirm, Try again, framing, the item's photo list,
deleting a photo with its cutout, and the tiles' cutouts (photo_looks). The database's own rules (who may write what, the
claim) are proven in tests/db/test_cutouts.py."""
import asyncio
import io
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from app import cutouts
from app.cutouts import CutoutWorker, PhotoProblem, encode_webp, fake_remover, make_cutout, trim_to_object
from app.db import DbError
from app.photos import look_fields, photo_looks
from app.storage import StorageError
from test_api import AUTH, ITEM, USER_A, FakeSupabase, client, use  # noqa: F401 (client is a fixture)

USER_B = '22222222-2222-4222-8222-222222222222'
PHOTO = '44444444-4444-4444-8444-444444444444'
PATH = f'{USER_A}/{PHOTO}.jpg'
BACKEND = Path(__file__).resolve().parents[1]


def jpeg(size=(400, 300), bg=(235, 232, 225), box=(140, 90, 260, 230), fill=(180, 30, 40)) -> bytes:
    """A thing on a plain table: a flat background with a coloured box on it."""
    img = Image.new('RGB', size, bg)
    if box:
        ImageDraw.Draw(img).rectangle(box, fill=fill)
    out = io.BytesIO()
    img.save(out, 'JPEG', quality=92)
    return out.getvalue()


def webp_of(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    assert img.format == 'WEBP'
    return img


# --- the picture --------------------------------------------------------------------------------------------------

def test_trim_keeps_the_object_and_a_small_margin():
    rgba = Image.new('RGBA', (500, 400), (0, 0, 0, 0))
    ImageDraw.Draw(rgba).rectangle((100, 50, 299, 249), fill=(10, 200, 10, 255))   # 200 x 200
    out = trim_to_object(rgba)
    assert out.size == (208, 208)            # 2% of 200 = 4 px each side
    assert out.getpixel((0, 0))[3] == 0 and out.getpixel((104, 104))[3] == 255


def test_trim_stays_inside_the_picture_and_refuses_an_empty_one():
    rgba = Image.new('RGBA', (100, 100), (0, 0, 0, 0))
    ImageDraw.Draw(rgba).rectangle((0, 0, 59, 99), fill=(1, 2, 3, 255))
    assert trim_to_object(rgba).size == (64, 100)
    with pytest.raises(PhotoProblem, match='Nothing was found'):
        trim_to_object(Image.new('RGBA', (50, 50), (0, 0, 0, 0)))


def test_the_cutout_is_webp_with_transparency_and_capped():
    rgba = Image.new('RGBA', (3000, 1500), (0, 0, 0, 0))
    ImageDraw.Draw(rgba).ellipse((0, 0, 2999, 1499), fill=(200, 100, 50, 255))
    img = webp_of(encode_webp(rgba))
    assert img.mode == 'RGBA' and max(img.size) == 1024 and img.size == (1024, 512)
    assert img.getpixel((0, 0))[3] == 0 and img.getpixel((512, 256))[3] > 250
    assert not img.info.get('exif') and not img.info.get('icc_profile')


def test_the_fake_cuts_a_thing_off_a_plain_table_and_trims_to_it():
    img = webp_of(make_cutout(jpeg(), fake_remover))
    # The box is 121 x 141 px; trimmed with a small margin (and a touch of softening at the edge).
    assert 120 <= img.width <= 135 and 140 <= img.height <= 155
    w, h = img.size
    assert img.getpixel((w // 2, h // 2))[3] == 255 and img.getpixel((0, 0))[3] < 40


def test_the_fake_falls_back_to_an_ellipse_on_a_busy_photo():
    noisy = Image.effect_noise((300, 300), 120).convert('RGB')
    rgba = fake_remover(noisy)
    assert rgba.getpixel((150, 150))[3] == 255 and rgba.getpixel((2, 2))[3] == 0


def test_an_unreadable_file_is_a_photo_problem():
    with pytest.raises(PhotoProblem, match='could not be read'):
        make_cutout(b'not a jpeg', fake_remover)


def test_the_worker_module_never_loads_openai_or_rembg():
    """rembg is optional (requirements-cutouts.txt) and loaded only for the real model; the AI client never at all."""
    code = 'import sys, app.cutouts; print("app.ai" in sys.modules, "rembg" in sys.modules, "app.worker" in sys.modules)'
    out = subprocess.run([sys.executable, '-c', code], cwd=BACKEND, capture_output=True, text=True,
                         env={'SUPABASE_URL': 'http://127.0.0.1:54321', 'SUPABASE_ANON_KEY': 'x', 'SYSTEMROOT': 'C:\\Windows',
                              'PATH': ''})
    assert out.stdout.split() == ['False', 'False', 'False'], out.stderr


def test_fake_refuses_a_supabase_that_is_not_local():
    with pytest.raises(SystemExit, match='local Supabase only'):
        asyncio.run(cutouts.main(['--fake', '--once']))


# --- the worker ---------------------------------------------------------------------------------------------------

class FakeDb:
    def __init__(self, claimed=None, write_ok=True):
        self.claimed = list(claimed or [])
        self.write_ok = write_ok
        self.rpcs: list[tuple[str, dict]] = []
        self.writes: list[tuple[dict, dict]] = []

    async def rpc(self, name, args):
        self.rpcs.append((name, args))
        if name == 'fail_stale_cutouts':
            return 0
        assert name == 'claim_cutout'
        return [self.claimed.pop(0)] if self.claimed else []

    async def update(self, table, params, values):
        assert table == 'photos'
        self.writes.append((params, values))
        return [{'id': params['id'][3:]}] if self.write_ok else []


class FakeStorage:
    def __init__(self, data=None, download_error=None, upload_error=None):
        self.data = data if data is not None else jpeg()
        self.download_error, self.upload_error = download_error, upload_error
        self.downloads, self.uploads, self.removed = [], [], []

    async def download(self, path):
        self.downloads.append(path)
        if self.download_error:
            raise self.download_error
        return self.data

    async def upload(self, path, data, content_type='image/jpeg'):
        if self.upload_error:
            raise self.upload_error
        self.uploads.append((path, data, content_type))

    async def remove(self, paths):
        self.removed.extend(paths)


def claimed(**over):
    return {'id': PHOTO, 'owner_id': USER_A, 'item_id': ITEM, 'storage_path': PATH, 'cutout_path': None, 'turn': 90,
            'attempts': 1, 'max_attempts': 3, **over}


def work(db, storage, remover=fake_remover, **kw):
    w = CutoutWorker(db, storage, remover, name='c1', **kw)
    return asyncio.run(w.run_once())


def test_claim_then_done_writes_the_status_and_path_scoped_to_the_claim():
    db, storage = FakeDb([claimed()]), FakeStorage()
    assert work(db, storage) is True
    assert [n for n, _ in db.rpcs] == ['fail_stale_cutouts', 'claim_cutout']
    assert db.rpcs[1][1] == {'p_worker': 'c1', 'p_lease': '300 seconds'}
    assert storage.downloads == [PATH]
    (path, data, kind), = storage.uploads
    assert path.startswith(f'{USER_A}/{PHOTO}-cutout-') and path.endswith('.webp') and kind == 'image/webp'
    assert webp_of(data).mode == 'RGBA'
    params, values = db.writes[0]
    assert params == {'id': f'eq.{PHOTO}', 'owner_id': f'eq.{USER_A}', 'cutout_locked_by': 'eq.c1',
                      'cutout_status': 'eq.working', 'select': 'id'}
    assert values == {'cutout_status': 'done', 'cutout_path': path, 'cutout_error': None,
                      'cutout_locked_by': None, 'cutout_locked_at': None}
    assert storage.removed == []
    assert work(db, storage) is False            # nothing else waiting


def test_the_cutout_is_made_from_the_file_as_stored_never_turned():
    """photos.turn is 90 here: the cutout keeps the stored file's shape (wide), and the app turns it when showing it."""
    db, storage = FakeDb([claimed(turn=90)]), FakeStorage(jpeg(size=(600, 300), box=(100, 100, 499, 199)))
    work(db, storage)
    img = webp_of(storage.uploads[0][1])
    assert img.width > img.height


def test_a_model_failure_retries_with_backoff_then_fails():
    def broken(img):
        raise RuntimeError('onnx went wrong with secret details')
    db, storage = FakeDb([claimed(attempts=2)]), FakeStorage()
    before = datetime.now(timezone.utc)
    work(db, storage, broken, backoff_seconds=30)
    values = db.writes[0][1]
    assert values['cutout_status'] == 'queued' and values['cutout_error'] == 'The cutout model failed; will retry'
    wait = (datetime.fromisoformat(values['cutout_run_after']) - before).total_seconds()
    assert 59 <= wait <= 62                      # 30 s * 2^(2-1)
    assert storage.uploads == []

    db = FakeDb([claimed(attempts=3)])
    work(db, FakeStorage(), broken)
    values = db.writes[0][1]
    assert values['cutout_status'] == 'failed' and values['cutout_error'] == 'The cutout model failed. Gave up after 3 tries.'


def test_storage_trouble_retries_but_a_missing_file_fails_at_once():
    db = FakeDb([claimed()])
    work(db, FakeStorage(download_error=StorageError(503, {'message': 'down'})))
    assert db.writes[0][1]['cutout_status'] == 'queued'
    db = FakeDb([claimed()])
    work(db, FakeStorage(download_error=StorageError(404, {'message': 'not found'})))
    assert db.writes[0][1] == {'cutout_status': 'failed', 'cutout_error': 'The photo file is missing',
                               'cutout_locked_by': None, 'cutout_locked_at': None}
    db = FakeDb([claimed()])
    work(db, FakeStorage(upload_error=StorageError(500, {'message': 'full'})))
    assert db.writes[0][1]['cutout_status'] == 'queued' and 'Could not save the cutout' in db.writes[0][1]['cutout_error']


@pytest.mark.parametrize('photo, why', [
    (claimed(storage_path=f'{USER_B}/{PHOTO}.jpg'), 'does not belong'),   # someone else's file
])
def test_a_photo_that_is_not_the_owners_fails_before_any_download(photo, why):
    db, storage = FakeDb([photo]), FakeStorage()
    work(db, storage)
    assert storage.downloads == [] and storage.uploads == []
    assert db.writes[0][1]['cutout_status'] == 'failed' and why in db.writes[0][1]['cutout_error']


def test_nothing_to_cut_out_fails_at_once():
    def empty(img):
        return Image.new('RGBA', img.size, (0, 0, 0, 0))
    db = FakeDb([claimed()])
    work(db, FakeStorage(), empty)
    assert db.writes[0][1]['cutout_status'] == 'failed' and 'Nothing was found' in db.writes[0][1]['cutout_error']


def test_a_late_write_after_a_delete_or_takeover_matches_nothing_and_the_file_is_removed(caplog):
    db, storage = FakeDb([claimed()], write_ok=False), FakeStorage()
    work(db, storage)
    uploaded = storage.uploads[0][0]
    assert storage.removed == [uploaded]
    assert 'dropped' in caplog.text


def test_a_failed_done_write_removes_the_uploaded_file(caplog):
    """Review fix 1: the database refuses the done write after the upload; the file's path is saved nowhere, so it goes."""
    class DownDb(FakeDb):
        async def update(self, table, params, values):
            self.writes.append((params, values))
            raise DbError(503, {'message': 'down'})
    old = f'{USER_A}/{PHOTO}-cutout-old.webp'
    db, storage = DownDb([claimed(cutout_path=old)]), FakeStorage()
    work(db, storage)
    uploaded = storage.uploads[0][0]
    assert storage.removed == [uploaded]          # the new file only; the old one is still the row's
    assert 'retried after its lease' in caplog.text


def test_a_new_cutout_replaces_the_old_file():
    old = f'{USER_A}/{PHOTO}-cutout-old.webp'
    db, storage = FakeDb([claimed(cutout_path=old)]), FakeStorage()
    work(db, storage)
    assert storage.removed == [old]


def test_logs_carry_ids_and_statuses_never_keys(caplog):
    caplog.set_level('INFO')
    work(FakeDb([claimed()]), FakeStorage())
    assert PHOTO in caplog.text and 'done' in caplog.text and 'service-test' not in caplog.text


# --- the API: the switch, framing, Try again, the list, delete --------------------------------------------------

def calls_to(fake, part):
    return [c for c in fake.calls if part in c.url.path]


def upload(client, url):
    return client.post(url, headers=AUTH, files={'file': ('photo.jpg', jpeg(), 'image/jpeg')})


@pytest.mark.parametrize('url, last, wanted', [
    (f'/api/items/{ITEM}/photos', [], True),                              # the item's first photo: its main one
    (f'/api/items/{ITEM}/photos', [{'position': 0}], None),               # another: off
    (f'/api/items/{ITEM}/photos?cutout=false', [], None),
    (f'/api/items/{ITEM}/photos?cutout=true', [{'position': 2}], True),
])
def test_upload_sets_the_cut_out_switch(client, url, last, wanted):
    fake = use(client, FakeSupabase([(200, [{'id': ITEM}]), (200, last), (200, {'Key': 'x'}), (201, [{'id': PHOTO}])]))
    assert upload(client, url).status_code == 201
    row = json.loads(calls_to(fake, '/rest/v1/photos')[-1].content)
    assert row.get('cutout_wanted') is wanted


def test_an_intake_upload_leaves_the_switch_to_confirm(client):
    fake = use(client, FakeSupabase([(200, {'Key': 'x'}), (201, [{'id': PHOTO}])]))
    assert upload(client, '/api/photos').status_code == 201
    assert 'cutout_wanted' not in json.loads(calls_to(fake, '/rest/v1/photos')[-1].content)


@pytest.mark.parametrize('body, sent', [
    ({'cutout_wanted': True}, {'cutout_wanted': True}),
    ({'cutout_wanted': False}, {'cutout_wanted': False}),
    ({'cutout_framing': {'zoom': 1.5, 'x': -0.2, 'y': 0.1}}, {'cutout_zoom': 1.5, 'cutout_x': -0.2, 'cutout_y': 0.1}),
    ({'taken_framing': None}, {'taken_zoom': None, 'taken_x': None, 'taken_y': None}),
    ({'turn': 90, 'cutout_wanted': True}, {'turn': 90, 'cutout_wanted': True}),
])
def test_patch_sends_only_what_was_sent(client, body, sent):
    fake = use(client, FakeSupabase([(200, [{'id': PHOTO}])]))
    r = client.patch(f'/api/photos/{PHOTO}', headers=AUTH, json=body)
    assert r.status_code == 200, r.text
    assert json.loads(fake.calls[0].content) == sent
    assert 'cutout_status' in fake.calls[0].url.params['select'] and 'cutout_path' not in fake.calls[0].url.params['select']


@pytest.mark.parametrize('body', [
    {}, {'cutout_wanted': None}, {'turn': None},
    {'cutout_status': 'done'}, {'cutout_path': f'{USER_A}/x.webp'},               # the worker's, never the owner's
    {'cutout_framing': {'zoom': 0.5, 'x': 0, 'y': 0}}, {'cutout_framing': {'zoom': 3.5, 'x': 0, 'y': 0}},
    {'taken_framing': {'zoom': 1, 'x': 2, 'y': 0}}, {'taken_framing': {'zoom': 1, 'x': 0}},
    {'cutout_framing': {'zoom': 1, 'x': 0, 'y': 0, 'w': 3}},
])
def test_patch_refuses_bad_bodies_before_the_database(client, body):
    fake = use(client, FakeSupabase())
    assert client.patch(f'/api/photos/{PHOTO}', headers=AUTH, json=body).status_code == 422
    assert fake.calls == []


def test_try_again_queues_a_failed_one_and_says_why_not_otherwise(client):
    fake = use(client, FakeSupabase([(200, [{'id': PHOTO, 'cutout_status': 'queued'}])]))
    r = client.post(f'/api/photos/{PHOTO}/cutout/retry', headers=AUTH)
    assert r.status_code == 200 and r.json()['cutout_status'] == 'queued'
    call = fake.calls[0]
    assert call.method == 'PATCH' and json.loads(call.content) == {'cutout_status': 'queued'}
    assert call.url.params['cutout_status'] == 'eq.failed' and call.url.params['cutout_wanted'] == 'is.true'
    use(client, FakeSupabase([(200, []), (200, [{'id': PHOTO}])]))
    assert client.post(f'/api/photos/{PHOTO}/cutout/retry', headers=AUTH).status_code == 409
    use(client, FakeSupabase([(200, []), (200, [])]))
    assert client.post(f'/api/photos/{PHOTO}/cutout/retry', headers=AUTH).status_code == 404


def test_the_list_signs_the_cutout_in_the_same_call_and_never_gives_its_path(client):
    cut = f'{USER_A}/{PHOTO}-cutout-abc.webp'
    row = {'id': PHOTO, 'item_id': ITEM, 'position': 0, 'turn': 0, 'storage_path': PATH, 'cutout_path': cut,
           'cutout_wanted': True, 'cutout_status': 'done', 'cutout_changed_at': '2026-12-09T10:00:00+00:00'}
    signed = [{'path': PATH, 'signedURL': '/object/sign/photos/a?token=1'}, {'path': cut, 'signedURL': '/object/sign/photos/c?token=2'}]
    fake = use(client, FakeSupabase([(200, [row]), (200, signed)]))
    body = client.get(f'/api/items/{ITEM}/photos', headers=AUTH).json()
    assert json.loads(fake.calls[1].content)['paths'] == [PATH, cut]
    assert body[0]['cutout_url'].endswith('token=2') and body[0]['url'].endswith('token=1')
    assert 'cutout_path' not in body[0] and 'storage_path' not in body[0] and body[0]['cutout_status'] == 'done'
    for col in ('cutout_wanted', 'cutout_status', 'cutout_error', 'cutout_changed_at', 'cutout_zoom', 'taken_zoom'):
        assert col in fake.calls[0].url.params['select']


def test_a_waiting_list_says_when_any_of_my_cutouts_last_moved(client):
    """Review fix 3: one queue serves all my items, so the item page measures "nothing has moved" against all of them."""
    row = {'id': PHOTO, 'item_id': ITEM, 'position': 0, 'turn': 0, 'storage_path': PATH, 'cutout_path': None,
           'cutout_wanted': True, 'cutout_status': 'queued', 'cutout_changed_at': '2026-12-09T10:00:00+00:00'}
    signed = [{'path': PATH, 'signedURL': '/object/sign/photos/a?token=1'}]
    fake = use(client, FakeSupabase([(200, [row]), (200, signed), (200, [{'cutout_changed_at': '2026-12-09T10:05:00+00:00'}])]))
    body = client.get(f'/api/items/{ITEM}/photos', headers=AUTH).json()
    assert body[0]['cutout_queue_moved_at'] == '2026-12-09T10:05:00+00:00'
    ask = fake.calls[2].url.params
    assert ask['order'] == 'cutout_changed_at.desc' and ask['limit'] == '1' and 'item_id' not in ask
    # nothing waiting: no extra ask, no field
    fake = use(client, FakeSupabase([(200, [{**row, 'cutout_status': 'done'}]), (200, signed)]))
    body = client.get(f'/api/items/{ITEM}/photos', headers=AUTH).json()
    assert len(fake.calls) == 2 and 'cutout_queue_moved_at' not in body[0]


def test_deleting_a_photo_removes_its_cutout_and_one_made_meanwhile(client):
    cut = f'{USER_A}/{PHOTO}-cutout-a.webp'
    late = f'{USER_A}/{PHOTO}-cutout-b.webp'
    fake = use(client, FakeSupabase([(200, [{'id': PHOTO, 'storage_path': PATH, 'cutout_path': cut}]), (200, []),
                                     (200, [{'id': PHOTO, 'cutout_path': late}]), (200, [])]))
    assert client.delete(f'/api/photos/{PHOTO}', headers=AUTH).status_code == 204
    removes = [json.loads(c.content)['prefixes'] for c in calls_to(fake, '/storage/v1/object/photos')]
    assert removes == [[PATH, cut], [late]]


def test_deleting_an_item_removes_its_cutouts_too(client):
    cut = f'{USER_A}/{PHOTO}-cutout-a.webp'
    fake = use(client, FakeSupabase([(200, [{'storage_path': PATH, 'cutout_path': cut}, {'storage_path': 'u/2.jpg', 'cutout_path': None}]),
                                     (200, []), (200, [{'id': ITEM}])]))
    assert client.delete(f'/api/items/{ITEM}', headers=AUTH).status_code == 204
    assert json.loads(fake.calls[1].content) == {'prefixes': [PATH, cut, 'u/2.jpg']}


def test_deleting_an_item_while_a_photo_is_cut_out_removes_a_cutout_made_meanwhile(client):
    """Review fix 2: the worker writes a new cutout between the read and the delete; the photo rows go first, saying
    their paths, so the late file is removed too. A write after that matches no row (the worker removes its own file)."""
    cut = f'{USER_A}/{PHOTO}-cutout-a.webp'
    late = f'{USER_A}/{PHOTO}-cutout-late.webp'
    fake = use(client, FakeSupabase([
        (200, [{'storage_path': PATH, 'cutout_path': cut, 'cutout_status': 'working'}]),
        (200, []),                                                   # the files read
        (200, [{'cutout_path': late}]),                              # the photo rows, deleted
        (200, []),                                                   # the late file
        (200, [{'id': ITEM}]),                                       # the item
    ]))
    assert client.delete(f'/api/items/{ITEM}', headers=AUTH).status_code == 204
    removes = [json.loads(c.content)['prefixes'] for c in calls_to(fake, '/storage/v1/object/photos')]
    assert removes == [[PATH, cut], [late]]
    rows_delete = calls_to(fake, '/rest/v1/photos')[-1]
    assert rows_delete.method == 'DELETE' and rows_delete.url.params['item_id'] == f'eq.{ITEM}'
    assert fake.calls[-1].url.path == '/rest/v1/items'


def test_deleting_an_item_with_nothing_cutting_leaves_the_rows_to_the_cascade(client):
    fake = use(client, FakeSupabase([(200, [{'storage_path': PATH, 'cutout_path': None, 'cutout_status': 'done'}]),
                                     (200, []), (200, [{'id': ITEM}])]))
    assert client.delete(f'/api/items/{ITEM}', headers=AUTH).status_code == 204
    assert [c.method for c in fake.calls] == ['GET', 'DELETE', 'DELETE'] and fake.calls[2].url.path == '/rest/v1/items'


# --- confirm: the review card's switches -------------------------------------------------------------------------

def test_confirm_switches_on_the_cards_cutouts_after_the_save_on_that_item_only(client):
    from test_intake_confirm import SIGNED, job_row
    from test_intake import JOB
    extra = '99999999-9999-4999-8999-999999999999'
    fake = use(client, FakeSupabase([(200, [job_row()]), (200, [{'id': ITEM}]), (200, [{'id': PHOTO}]),
                                     (200, [job_row('done')]), SIGNED]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH,
                    json={'items': [{'name': 'Zelda', 'category_id': '33333333-3333-4333-8333-333333333333'}],
                          'extra_photo_ids': [extra], 'cutout_photo_ids': [PHOTO]})
    assert r.status_code == 200, r.text
    switch = [c for c in fake.calls if c.method == 'PATCH' and c.url.path == '/rest/v1/photos']
    assert len(switch) == 1 and json.loads(switch[0].content) == {'cutout_wanted': True}
    assert switch[0].url.params['item_id'] == f'eq.{ITEM}' and switch[0].url.params['id'] == f'in.({PHOTO})'
    assert switch[0].headers['authorization'] == 'Bearer good'


def test_confirm_switches_the_cutouts_on_before_the_jobs_re_read(client):
    """Review fix 4: the switch goes right after the commit, so a re-read that fails afterwards can't drop it."""
    from test_intake_confirm import job_row
    from test_intake import JOB
    fake = use(client, FakeSupabase([(200, [job_row()]), (200, [{'id': ITEM}]), (200, [{'id': PHOTO}]),
                                     (500, {'message': 'db down'})]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH,
                    json={'items': [{'name': 'Zelda', 'category_id': '33333333-3333-4333-8333-333333333333'}],
                          'cutout_photo_ids': [PHOTO]})
    assert r.status_code >= 500
    calls = [(c.method, c.url.path) for c in fake.calls]
    assert calls.index(('PATCH', '/rest/v1/photos')) == calls.index(('POST', '/rest/v1/rpc/confirm_intake_job')) + 1


def test_confirm_with_no_cutouts_touches_no_photo(client):
    from test_intake_confirm import SIGNED, job_row
    from test_intake import JOB
    fake = use(client, FakeSupabase([(200, [job_row()]), (200, [{'id': ITEM}]), (200, [job_row('done')]), SIGNED]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH,
                    json={'items': [{'name': 'Zelda', 'category_id': '33333333-3333-4333-8333-333333333333'}]})
    assert r.status_code == 200, r.text
    assert not [c for c in fake.calls if c.method == 'PATCH']


def test_cutouts_go_with_one_item(client):
    fake = use(client, FakeSupabase())
    r = client.post('/api/intake/jobs/11111111-1111-4111-8111-111111111111/confirm', headers=AUTH,
                    json={'items': [{'name': 'A', 'category_id': '33333333-3333-4333-8333-333333333333'},
                                    {'name': 'B', 'category_id': '33333333-3333-4333-8333-333333333333'}],
                          'cutout_photo_ids': [PHOTO]})
    assert r.status_code == 422 and fake.calls == []


# --- tiles: photo_looks -----------------------------------------------------------------------------------------

class LooksDb:
    def __init__(self, rows):
        self.rows, self.calls = rows, []

    async def rpc(self, name, args):
        self.calls.append((name, args))
        return self.rows


class SignStorage:
    def __init__(self):
        self.signed = []

    async def sign(self, paths, expires_in=3600):
        self.signed.append((paths, expires_in))
        return {p: f'https://signed/{p}' for p in paths}


def test_photo_looks_signs_shown_cutouts_once_and_gives_framing():
    cut = f'{USER_A}/a-cutout.webp'
    db = LooksDb([
        {'storage_path': 'u/a.jpg', 'turn': 90, 'cutout_path': cut, 'cutout_zoom': '1.2500', 'cutout_x': 0, 'cutout_y': '-0.1',
         'taken_zoom': None, 'taken_x': None, 'taken_y': None},
        {'storage_path': 'u/b.jpg', 'turn': 0, 'cutout_path': None, 'cutout_zoom': None, 'cutout_x': None, 'cutout_y': None,
         'taken_zoom': 2, 'taken_x': 0.5, 'taken_y': 0},
        {'storage_path': 'u/not-asked.jpg', 'turn': 180},
    ])
    storage = SignStorage()
    looks = asyncio.run(photo_looks(db, storage, ['u/b.jpg', 'u/a.jpg', None, 'u/c.jpg'], expires_in=60))
    assert db.calls == [('photo_turns', {'p_paths': ['u/a.jpg', 'u/b.jpg', 'u/c.jpg']})]
    assert storage.signed == [([cut], 60)]
    assert looks['u/a.jpg'] == {'turn': 90, 'cutout_url': f'https://signed/{cut}',
                                'cutout_framing': {'zoom': 1.25, 'x': 0.0, 'y': -0.1}, 'framing': None}
    assert looks['u/b.jpg'] == {'turn': 0, 'cutout_url': None, 'cutout_framing': None, 'framing': {'zoom': 2.0, 'x': 0.5, 'y': 0.0}}
    assert set(looks) == {'u/a.jpg', 'u/b.jpg'}
    assert look_fields(looks['u/a.jpg']) == {'photo_cutout_url': f'https://signed/{cut}',
                                             'photo_cutout_framing': {'zoom': 1.25, 'x': 0.0, 'y': -0.1}}
    assert look_fields(looks['u/b.jpg'], '') == {'framing': {'zoom': 2.0, 'x': 0.5, 'y': 0.0}}
    assert look_fields(None) == {}


def test_photo_looks_without_cutouts_signs_nothing():
    storage = SignStorage()
    looks = asyncio.run(photo_looks(LooksDb([{'storage_path': 'u/a.jpg', 'turn': 90}]), storage, ['u/a.jpg']))
    assert storage.signed == [] and looks['u/a.jpg']['turn'] == 90 and look_fields(looks['u/a.jpg']) == {}


def test_a_collection_tile_and_its_cover_carry_the_cutout(client):
    cut = f'{USER_A}/{PHOTO}-cutout.webp'
    summary = {'id': 'c1', 'name': 'Toys', 'parent_id': None, 'depth': 0, 'created_at': 'x', 'updated_at': 'x', 'shared': False,
               'subcollections': 0, 'things': 1, 'own_things': 1, 'sets': 0, 'cover_path': None,
               'mosaic_item_ids': [ITEM], 'mosaic_names': ['Zelda'], 'mosaic_paths': [PATH]}
    looks = [{'storage_path': PATH, 'turn': 0, 'cutout_path': cut, 'cutout_zoom': None, 'cutout_x': None, 'cutout_y': None,
              'taken_zoom': None, 'taken_x': None, 'taken_y': None}]
    fake = use(client, FakeSupabase([(200, [summary]), (200, [{'path': PATH, 'signedURL': '/s/p?t=1'}]), (200, looks),
                                     (200, [{'path': cut, 'signedURL': '/s/c?t=2'}])]))
    out = client.get('/api/collections', headers=AUTH).json()
    tile = out[0]['mosaic'][0]
    assert tile['url'].endswith('t=1') and tile['cutout_url'].endswith('t=2') and 'cutout_framing' not in tile
    assert len(calls_to(fake, '/rpc/photo_turns')) == 1
