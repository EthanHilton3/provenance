"""Photo upload, listing and delete.

A photo is two things that must stay together: a file in the private `photos` bucket and a row in `photos`.
Both are written as the signed-in user (RLS and the bucket policies apply). We never return or log a public URL;
reads go through signed URLs that expire in an hour, and the stored path is not returned at all.

Failure handling, so nothing is orphaned silently:
* upload: file first, then the row. If the row fails, the file is deleted again; if that also fails it is logged.
* delete: file first, then the row. If the file step fails nothing changed; if the row step fails the row is
  still there, so deleting again finishes the job. (Row first would leave a file nobody could find or retry.)
  A photo's cutout (V4a, made by app/cutouts.py) is a second file beside it and goes with it, the same way.
"""
import logging
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import AuthUser, current_user, db_for, storage_for
from .db import DbError, Rest
from .images import CleanPhoto, NotSupported, Unreadable, clean_photo
from .storage import SIGNED_URL_SECONDS, Storage, StorageError

logger = logging.getLogger(__name__)
router = APIRouter()

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # a 48 MP HEIC is about 10 MB
# U3: `turn` is how far the photo is turned for showing (0, 90, 180 or 270, clockwise); the file is never rewritten.
# V4a: the cutout (the owner's switch, the worker's status, when it last changed and why it failed) and the framing
# numbers for each version (null: the default framing). The cutout's file path stays private like storage_path; a list
# gives a signed `cutout_url` instead.
CUTOUT_COLUMNS = ('cutout_wanted,cutout_status,cutout_error,cutout_changed_at,'
                  'cutout_zoom,cutout_x,cutout_y,taken_zoom,taken_x,taken_y')
PUBLIC_COLUMNS = 'id,item_id,intake_job_id,taken_at,width,height,position,turn,created_at,' + CUTOUT_COLUMNS
TURNS = (0, 90, 180, 270)
PRIVATE = ('storage_path', 'cutout_path')


def _public(row: dict) -> dict:
    return {k: v for k, v in row.items() if k not in PRIVATE}


def _framing(zoom, x, y) -> dict | None:
    """A version's framing as {zoom, x, y} numbers, or None for the default framing."""
    if zoom is None or x is None or y is None:
        return None
    return {'zoom': float(zoom), 'x': float(x), 'y': float(y)}


async def photo_looks(db: Rest, storage: Storage, paths, expires_in: int = SIGNED_URL_SECONDS) -> dict[str, dict]:
    """U3 and V4a: how each of these photos (by storage path) is shown on a tile, for those that differ from a plain
    photo: {'turn': 0 to 270, 'cutout_url': a signed URL or None, 'cutout_framing': {zoom, x, y} or None,
    'framing': the photo-as-taken's {zoom, x, y} or None}. A path missing from the answer is a plain, unturned photo.
    One call to photo_turns() in the database (RLS: a user's own; the service role, for the shared link, only what it
    asks for), then one signing call for the cutouts, only if there are any. Fails soft, as signing does."""
    wanted = {p for p in paths if p}
    if not wanted:
        return {}
    try:
        rows = await db.rpc('photo_turns', {'p_paths': sorted(wanted)})
    except DbError as e:
        logger.warning('Could not read photo turns: %s', e)
        return {}
    if not isinstance(rows, list):
        return {}
    rows = [r for r in rows if isinstance(r, dict) and r.get('storage_path') in wanted]
    cutouts = sorted({r['cutout_path'] for r in rows if r.get('cutout_path')})
    urls: dict = {}
    if cutouts:
        try:
            urls = await storage.sign(cutouts, expires_in=expires_in)
        except StorageError as e:   # the photo as taken shows instead
            logger.warning('Could not sign cutout URLs: %s', e)
    out = {}
    for r in rows:
        url = urls.get(r['cutout_path']) if r.get('cutout_path') else None
        out[r['storage_path']] = {
            'turn': r.get('turn') if r.get('turn') in TURNS else 0,
            'cutout_url': url,
            'cutout_framing': _framing(r.get('cutout_zoom'), r.get('cutout_x'), r.get('cutout_y')) if url else None,
            'framing': _framing(r.get('taken_zoom'), r.get('taken_x'), r.get('taken_y')),
        }
    return out


def look_fields(look: dict | None, prefix: str = 'photo_') -> dict:
    """The tile's cutout and framing for one photo, to add beside its URL and turn: only what is set, so a plain photo's
    payload is as before. `photo_cutout_url` and `photo_cutout_framing` (a cutout to show, framed), `photo_framing` (the
    photo as taken, framed). In a mosaic entry (prefix ''): `cutout_url`, `cutout_framing`, `framing`."""
    if not look:
        return {}
    out = {}
    if look.get('cutout_url'):
        out[f'{prefix}cutout_url'] = look['cutout_url']
        if look.get('cutout_framing'):
            out[f'{prefix}cutout_framing'] = look['cutout_framing']
    if look.get('framing'):
        out[f'{prefix}framing'] = look['framing']
    return out


async def photo_turns(db: Rest, paths) -> dict[str, int]:
    """U3: the turn of each of these photos (by storage path) that is turned; a path missing from the answer is 0. The
    lists, mosaics and the shared link get their paths from functions that don't carry the turn, so each asks here once,
    after signing (photo_turns() in the database: RLS gives a user only their own; the service role, for the shared
    link, only what it asks for). Fails soft, as signing does: the photos show unturned rather than not at all."""
    wanted = {p for p in paths if p}
    if not wanted:
        return {}
    try:
        rows = await db.rpc('photo_turns', {'p_paths': sorted(wanted)})
    except DbError as e:
        logger.warning('Could not read photo turns: %s', e)
        return {}
    if not isinstance(rows, list):
        return {}
    return {r['storage_path']: r['turn'] for r in rows
            if isinstance(r, dict) and r.get('storage_path') in wanted and r.get('turn') in TURNS[1:]}


async def _item_exists(db: Rest, item_id: UUID) -> bool:
    return bool(await db.select('items', {'select': 'id', 'id': f'eq.{item_id}'}))


async def _discard(storage: Storage, path: str) -> None:
    """Best effort cleanup of a file whose row could not be saved. Loud if it fails, never silent."""
    try:
        await storage.remove([path])
    except StorageError as e:
        logger.error('Orphaned photo file %s (its row was not saved, and the cleanup failed too): %s', path, e)


async def remove_item_photos(db: Rest, storage: Storage, item_id: UUID) -> list[dict]:
    """Deleting an item cascades its photo rows in the database but cannot reach the files, so remove those first, each
    photo's cutout too (V4a). If that fails, raise before the item is touched: the item and its rows stay, and deleting
    again retries. Returns the rows read, for drop_cutting_photos."""
    rows = await db.select('photos', {'select': 'storage_path,cutout_path,cutout_status', 'item_id': f'eq.{item_id}'})
    try:
        await storage.remove([p for r in rows for p in (r['storage_path'], r.get('cutout_path')) if p])
    except StorageError as e:
        logger.error('Could not delete photo files for item %s: %s', item_id, e)
        raise HTTPException(502, detail={'message': 'Could not delete the photo files; nothing was deleted, try again'}) from None
    return rows


async def drop_cutting_photos(db: Rest, storage: Storage, item_id: UUID, rows: list[dict]) -> None:
    """V4a review fix 2. While one of the item's photos waits for or is being cut out, the cutout worker can write a new
    cutout between the read above and the item's delete, and the cascade would leave that file behind. So the photo rows
    go first, saying their cutout paths: a file that appeared meanwhile is removed here, and a write after this matches
    no row (the worker then removes its own file). Nothing cutting: nothing to do (the cascade is enough)."""
    if not any(r.get('cutout_status') in ('queued', 'working') for r in rows):
        return
    seen = {r.get('cutout_path') for r in rows}
    try:
        gone = await db.delete('photos', {'item_id': f'eq.{item_id}', 'select': 'cutout_path'})
    except DbError as e:   # the item's delete cascades them anyway; only a late cutout could be left
        logger.error('Could not delete the photo rows of item %s before it (%s); a late cutout may be left', item_id, e.status)
        return
    late = [r['cutout_path'] for r in gone if r.get('cutout_path') and r['cutout_path'] not in seen]
    if late:
        try:
            await storage.remove(late)
        except StorageError as e:
            logger.error('Orphaned cutout files %s (made while item %s was deleted): %s', late, item_id, e)


async def read_clean(file: UploadFile) -> CleanPhoto:
    """An upload, size-checked and cleaned by images.py (upright, at most 2048 px, JPEG, no metadata), or the plain-words
    refusal. Item photos and a collection's uploaded cover (CK3) both come through here."""
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, detail={'message': f'Photo is over the {MAX_UPLOAD_BYTES // 1024 // 1024} MB limit'})
    try:
        return await run_in_threadpool(clean_photo, data)  # CPU work: keep it off the event loop
    except NotSupported as e:
        raise HTTPException(415, detail={'message': str(e)}) from None
    except Unreadable as e:
        raise HTTPException(422, detail={'message': str(e)}) from None


async def store_file(storage: Storage, path: str, data: bytes) -> None:
    """Puts a cleaned photo in the bucket, or says plainly that it couldn't (a 502, logged): nothing was saved, so trying
    again is safe. Item photos and a collection's uploaded cover (CK3) both come through here."""
    try:
        await storage.upload(path, data)
    except StorageError as e:
        logger.error('Could not store photo file %s: %s', path, e)
        raise HTTPException(502, detail={'message': 'Could not save the photo, try again.'}) from None


async def _store(file: UploadFile, user: AuthUser, db: Rest, storage: Storage, item_id: UUID | None,
                 cutout: bool | None = None) -> dict:
    photo = await read_clean(file)
    photo_id = uuid4()
    path = f'{user.id}/{photo_id}.jpg'  # the owner prefix is what the table check and the bucket policies require
    row = {'id': str(photo_id), 'storage_path': path, 'width': photo.width, 'height': photo.height,
           'taken_at': photo.taken_at.isoformat() if photo.taken_at else None}
    if item_id:
        # Same table rule as everywhere else: `position` orders photos within an item, so append after the last.
        last = await db.select('photos', {'select': 'position', 'item_id': f'eq.{item_id}',
                                          'order': 'position.desc', 'limit': '1'})
        row.update(item_id=str(item_id), position=last[0]['position'] + 1 if last else 0)
        # V4a: the Cut out switch. Unsaid, it is on for an item's first photo (its main one) and off for the rest
        # (VISUAL_DIRECTION 6.4). On, the database queues it for the cutout worker.
        wanted = cutout if cutout is not None else not last
        if wanted:
            row['cutout_wanted'] = True

    await store_file(storage, path, photo.jpeg)
    try:
        rows = await db.insert('photos', row)
    except DbError:
        await _discard(storage, path)
        raise
    return _public(rows[0])


@router.post('/items/{item_id}/photos', status_code=201)
async def upload_item_photo(item_id: UUID, file: UploadFile, cutout: bool | None = None,
                            user: AuthUser = Depends(current_user),
                            db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """`?cutout=true|false` (V4a): the photo's Cut out switch; unsaid, on for the item's first photo only."""
    if not await _item_exists(db, item_id):  # RLS hides other people's items, so theirs is a 404 too
        raise HTTPException(404, 'No such item')
    return await _store(file, user, db, storage, item_id, cutout)


@router.post('/photos', status_code=201)
async def upload_unattached_photo(file: UploadFile, user: AuthUser = Depends(current_user),
                                  db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """For intake: a photo with no item yet (the photos table allows a null item_id)."""
    return await _store(file, user, db, storage, None)


@router.get('/items/{item_id}/photos')
async def list_item_photos(item_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """Each photo with a signed URL good for an hour (`url` is null if the file is missing), and V4a's cutout: the
    switch, the status, when it last changed and the reason a failed one gave, the framing numbers, and `cutout_url`
    once a cutout file exists (signed in the same call)."""
    rows = await db.select('photos', {'select': f'{PUBLIC_COLUMNS},storage_path,cutout_path', 'item_id': f'eq.{item_id}',
                                      'order': 'position.asc,created_at.asc'})
    if not rows:
        if not await _item_exists(db, item_id):
            raise HTTPException(404, 'No such item')
        return []
    urls = await storage.sign([r['storage_path'] for r in rows] + [r['cutout_path'] for r in rows if r.get('cutout_path')])
    moved = await _queue_moved_at(db) if any(_cutting(r) for r in rows) else None
    return [{**_public(r), 'url': urls.get(r['storage_path']), 'url_expires_in': SIGNED_URL_SECONDS,
             'cutout_url': urls.get(r['cutout_path']) if r.get('cutout_path') else None,
             **({'cutout_queue_moved_at': moved} if moved else {})} for r in rows]


def _cutting(row: dict) -> bool:
    return bool(row.get('cutout_wanted')) and row.get('cutout_status') in ('queued', 'working')


async def _queue_moved_at(db: Rest) -> str | None:
    """V4a review fix 3: when any of my photos' cutouts last moved (claimed, done, failed), across all my items. One
    queue serves them all, so an item's photos can wait minutes behind other items' while the worker is busy; the item
    page says "Waiting for the cutout worker" only when nothing of mine has moved. Best effort: None on failure."""
    try:
        rows = await db.select('photos', {'select': 'cutout_changed_at', 'cutout_changed_at': 'not.is.null',
                                          'order': 'cutout_changed_at.desc', 'limit': '1'})
    except DbError as e:
        logger.warning('Could not read when the cutout queue last moved: %s', e.status)
        return None
    return rows[0]['cutout_changed_at'] if rows else None


MAX_SIGN = 50  # a card holds 4 read photos and 15 added ones; room to spare, never a whole library


def _photo_ids(raw: str) -> list[UUID]:
    """`ids` as comma-separated UUIDs, 1 to MAX_SIGN, each once, in the order given; a 422 otherwise."""
    parts = [p.strip() for p in raw.split(',') if p.strip()]
    if not 1 <= len(parts) <= MAX_SIGN:
        raise HTTPException(422, detail={'message': f'Ask for 1 to {MAX_SIGN} photos'})
    try:
        ids = [UUID(p) for p in parts]
    except ValueError:
        raise HTTPException(422, detail={'message': 'That is not a photo id'}) from None
    return list(dict.fromkeys(ids))


@router.get('/photos')
async def sign_photos(ids: str, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """Fresh signed URLs for some of my photos, by id (`?ids=a,b`), in the order asked. For photos added on a review card
    ("Add photo", P1): the card keeps only their ids on this device, and after a reload it asks here again, since a
    preview made on the device is gone and a signed URL lasts an hour (Ethan's check of batch U, 2026-12-09). As the user,
    so RLS gives only my own: another owner's photo or a gone one is simply left out (the card drops it). Each says
    whether it is on an item or in a job, so the card can tell a photo still its own from one saved elsewhere."""
    wanted = _photo_ids(ids)
    rows = await db.select('photos', {'select': f'{PUBLIC_COLUMNS},storage_path',
                                      'id': f'in.({",".join(str(i) for i in wanted)})'})
    urls = {}
    if rows:
        try:
            urls = await storage.sign([r['storage_path'] for r in rows])
        except StorageError as e:  # the card still works without pictures
            logger.warning('Could not sign photo URLs: %s', e)
    order = {str(i): n for n, i in enumerate(wanted)}
    rows.sort(key=lambda r: order.get(r['id'], len(order)))
    return [{**_public(r), 'url': urls.get(r['storage_path']), 'url_expires_in': SIGNED_URL_SECONDS} for r in rows]


class Framing(BaseModel):
    """V4a: one version's framing on a tile (VISUAL_DIRECTION 6.4, Adjust): laid out the default way, then scaled by
    `zoom` (1 to 3) about the tile's centre and moved by `x` and `y`, fractions of the tile's width and height."""
    model_config = ConfigDict(extra='forbid')
    zoom: float = Field(ge=1, le=3)
    x: float = Field(ge=-1, le=1)
    y: float = Field(ge=-1, le=1)


class PhotoPatch(BaseModel):
    """What the owner may change on a photo: its turn (U3), its Cut out switch and each version's framing (V4a; null
    puts the default framing back). Send at least one."""
    model_config = ConfigDict(extra='forbid')
    turn: Literal[0, 90, 180, 270] | None = None
    cutout_wanted: bool | None = None
    cutout_framing: Framing | None = None
    taken_framing: Framing | None = None

    @model_validator(mode='after')
    def _something(self):
        if not self.model_fields_set:
            raise ValueError('Send a turn, the Cut out switch or a framing')
        if 'turn' in self.model_fields_set and self.turn is None:
            raise ValueError('A turn is 0, 90, 180 or 270')
        if 'cutout_wanted' in self.model_fields_set and self.cutout_wanted is None:
            raise ValueError('Cut out is on or off')
        return self

    def values(self) -> dict:
        out: dict = {}
        sent = self.model_fields_set
        if 'turn' in sent:
            out['turn'] = self.turn
        if 'cutout_wanted' in sent:
            out['cutout_wanted'] = self.cutout_wanted
        for version, prefix in (('cutout_framing', 'cutout_'), ('taken_framing', 'taken_')):
            if version in sent:
                f = getattr(self, version)
                out.update({f'{prefix}zoom': f.zoom if f else None, f'{prefix}x': f.x if f else None,
                            f'{prefix}y': f.y if f else None})
        return out


@router.patch('/photos/{photo_id}')
async def turn_photo(photo_id: UUID, body: PhotoPatch, db: Rest = Depends(db_for)):
    """U3: keeps a photo's turn (0, 90, 180 or 270, clockwise) for every view, tile and the AI. Only the row changes; the
    file is never rewritten, so turning on to 0 undoes it. A small write of its own, not through the item's version
    check: the turn belongs to the photo, is a whole value (not a step), and the last one chosen is the one wanted. As
    the user, so RLS keeps it to one's own photos: another owner's (or a missing one) is 404.
    V4a, the same way: the Cut out switch (on queues the photo for the cutout worker, unless its cutout is already made;
    off keeps the file) and each version's framing. The worker's own columns are never written here (the database
    refuses them from an owner)."""
    rows = await db.update('photos', {'id': f'eq.{photo_id}', 'select': PUBLIC_COLUMNS}, body.values())
    if not rows:
        raise HTTPException(404, detail={'message': 'That photo isn\'t there any more.'})
    return rows[0]


@router.post('/photos/{photo_id}/cutout/retry')
async def retry_cutout(photo_id: UUID, db: Rest = Depends(db_for)):
    """V4a, "Try again" on a cutout that failed: back in the worker's queue with fresh tries. 404 for a photo that isn't
    mine or is gone; 409 when its cutout isn't a failed one with the switch on (done, waiting, or switched off)."""
    rows = await db.update('photos', {'id': f'eq.{photo_id}', 'cutout_status': 'eq.failed', 'cutout_wanted': 'is.true',
                                      'select': PUBLIC_COLUMNS}, {'cutout_status': 'queued'})
    if rows:
        return rows[0]
    if await db.select('photos', {'select': 'id', 'id': f'eq.{photo_id}'}):
        raise HTTPException(409, detail={'message': 'This cutout is not waiting to be tried again.'})
    raise HTTPException(404, detail={'message': 'That photo isn\'t there any more.'})


@router.post('/photos/{photo_id}/main', status_code=204)
async def make_main_photo(photo_id: UUID, db: Rest = Depends(db_for)):
    """U3: "Make main": the photo goes first among its item's photos (the main one shows on every tile), the rest keep
    their order after it; one statement in the database, with the item's photos locked. 404 for a photo that isn't mine,
    isn't on an item, or is gone."""
    try:
        await db.rpc('make_main_photo', {'p_photo_id': str(photo_id)})
    except DbError as e:
        if isinstance(e.body, dict) and e.body.get('code') == 'PT404':
            raise HTTPException(404, detail={'message': 'That photo isn\'t there any more.'}) from None
        raise


@router.delete('/photos/{photo_id}/unattached', status_code=204)
async def delete_unattached_photo(photo_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """For photos added on a review card ("Add photo", P1) that were never saved: deletes the photo only while it is on
    no item and in no job; 409 otherwise (another tab saved it onto an item), 404 if it is not yours or gone.

    Row first, here: the delete is conditional (item_id and intake_job_id null) and atomic, so a confirm that attaches
    the photo at the same moment either wins (the delete matches nothing: 409, the file stays) or loses (the photo is
    gone before confirm locks it: confirm's 404). If the file step fails after the row is gone, it is logged."""
    rows = await db.delete('photos', {'id': f'eq.{photo_id}', 'item_id': 'is.null', 'intake_job_id': 'is.null',
                                      'select': 'id,storage_path'})
    if not rows:
        if await db.select('photos', {'select': 'id', 'id': f'eq.{photo_id}'}):
            raise HTTPException(409, detail={'message': 'This photo is saved on an item or in a job; it was not deleted'})
        raise HTTPException(404, 'No such photo')
    try:
        await storage.remove([rows[0]['storage_path']])
    except StorageError as e:
        logger.error('Deleted the row of unattached photo %s but not its file %s: %s', photo_id, rows[0]['storage_path'], e)


@router.delete('/photos/{photo_id}', status_code=204)
async def delete_photo(photo_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The photo's file and its cutout's (V4a), then the row. The row's delete says which cutout it had: one the worker
    finished in between (after the first read) is removed too, so it isn't left behind."""
    rows = await db.select('photos', {'select': 'id,storage_path,cutout_path', 'id': f'eq.{photo_id}'})
    if not rows:
        raise HTTPException(404, 'No such photo')
    files = [p for p in (rows[0]['storage_path'], rows[0].get('cutout_path')) if p]
    try:
        await storage.remove(files)
    except StorageError as e:
        logger.error('Could not delete the file for photo %s: %s', photo_id, e)
        raise HTTPException(502, detail={'message': 'Could not delete the photo file; nothing was deleted, try again'}) from None
    try:
        gone = await db.delete('photos', {'id': f'eq.{photo_id}', 'select': 'id,cutout_path'})
    except DbError as e:
        logger.error('Deleted the file for photo %s but not its row: %s', photo_id, e)
        raise HTTPException(502, detail={'message': 'The file is gone but the record was not deleted; delete again to finish'}) from None
    late = [r['cutout_path'] for r in gone or [] if isinstance(r, dict) and r.get('cutout_path') and r['cutout_path'] not in files]
    if late:
        try:
            await storage.remove(late)
        except StorageError as e:
            logger.error('Orphaned cutout file of deleted photo %s: %s', photo_id, e)
