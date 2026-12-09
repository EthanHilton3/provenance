"""Intake jobs: queue uploaded photos for the AI worker, read back its proposals, and confirm or discard them.
No AI call happens here.

Every write goes through a database function called with the signed-in user's token, so the owner is auth.uid():
* create_intake_jobs(): photo ownership, the daily limit, the batch occasion and the photo-to-job links.
* confirm_intake_job(): creates the items, links the photo, marks the job done, in one transaction, after locking the
  job row; a second confirm (double tap, another tab) gets a 409 and creates nothing.
* discard_intake_job() and retry_intake_job().
Reads go through RLS. The worker (worker.py) fills in `card`.

The card is the model's output and is never trusted: what gets saved is what the owner sends to confirm, validated
here against the same ItemCreate model as a hand-made item, and checked again by the database function.

One job per photo, or per stack (P1): 2 to 4 photos of one item (front, back, spine, a detail) that the AI reads in one
call and that give one card. "single": one item in the photo or stack (Luna). "group": many items in one photo (Sol);
never stacked. A group photo yields many items; each item after the first gets its own copy of the photo file (copied
inside Storage, as the user), so every item owns its photo exactly as a hand-made one does. A single card saves every
photo of its job onto the item, main photo first, plus any photo added on the card ("Add photo", which the AI did not
read).
"""
import asyncio
import logging
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import gtin
from .auth import AuthUser, current_user, db_for, storage_for
from .barcodes import RELEASE_SELECT, _product_of, _public_release
from .upc import hints
from .db import DbError, Rest
from .givers import PLAIN
from .items import ItemCreate, with_full_price
from .storage import SIGNED_URL_SECONDS, Storage, StorageError

logger = logging.getLogger(__name__)
router = APIRouter()

COLUMNS = ('id,mode,status,card,error,attempts,max_attempts,occasion_id,barcode,barcode_source,barcode_lookup,'
           'photo_count,created_at,updated_at,'
           'photos(id,storage_path,item_id,width,height,position,turn,created_at),items!items_intake_job_fk(id,name),'
           # P2: the shared release the worker found by a barcode read off the photos (catalog facts only)
           f'barcode_release:releases!intake_jobs_barcode_release_id_fkey({RELEASE_SELECT})')
# A job's photos in order: the first is the main one, the one the AI was told is photo 1.
PHOTO_ORDER = {'photos.order': 'position.asc,created_at.asc'}
MAX_STACK = 4      # photos of one item in one AI call; create_intake_jobs() holds the same cap
MAX_EXTRA = 15     # photos added on a card ("Add photo"); confirm_intake_job() holds the same cap (15 from 2026-12-04)
Status = Literal['queued', 'processing', 'needs_review', 'done', 'failed', 'discarded']
OPEN = ('queued', 'processing', 'needs_review', 'failed')  # still needs something from the worker or the owner
HAS_CARD = {'needs_review', 'done'}
COPY_AT_ONCE = 4


class JobCreate(BaseModel):
    """`photo_ids`: one job per photo. `stacks` (P1): one job per stack, each 1 to 4 photos of one item in the order
    shot (the first is the main one); only single mode stacks. Send one or the other."""
    model_config = ConfigDict(extra='forbid')
    photo_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=50)
    stacks: list[list[UUID]] | None = Field(default=None, min_length=1, max_length=50)
    mode: Literal['single', 'group']
    occasion_id: UUID | None = None
    # A barcode the catalog did not know ("photograph the box" after a miss): kept with the one photo of one item.
    barcode: str | None = Field(default=None, max_length=40)
    # P2: barcodes read off the photos on the device, one code or null per stack, in the order of `stacks`. The
    # worker looks each up before the model reads the photos. One code per stack, one stack per code; "One item" only.
    stack_barcodes: list[str | None] | None = Field(default=None, max_length=50)

    @model_validator(mode='after')
    def _photos(self):
        if (self.photo_ids is None) == (self.stacks is None):
            raise ValueError('Send photo_ids or stacks')
        if self.stacks is not None:
            if any(not 1 <= len(s) <= MAX_STACK for s in self.stacks):
                raise ValueError(f'A stack holds 1 to {MAX_STACK} photos of one item')
            flat = [p for s in self.stacks for p in s]
            if len(flat) > 50:
                raise ValueError('Send between 1 and 50 photos')
            if len(set(flat)) != len(flat):
                raise ValueError('A photo is in more than one stack')
            if self.mode != 'single' and any(len(s) > 1 for s in self.stacks):
                raise ValueError('Only photos of one item can be stacked; a shelf photo goes on its own')
        return self

    @property
    def items_count(self) -> int:
        return len(self.stacks) if self.stacks is not None else len(self.photo_ids or [])

    @model_validator(mode='after')
    def _barcode(self):
        if self.barcode is not None:
            try:
                self.barcode = gtin.parse(self.barcode).code
            except gtin.BadBarcode as e:
                raise ValueError(str(e)) from None
            if self.mode != 'single' or self.items_count != 1:
                raise ValueError('A barcode goes with one photo of one item')
        if self.stack_barcodes is not None:
            if self.stacks is None or len(self.stack_barcodes) != len(self.stacks):
                raise ValueError('Send one barcode or null for each stack')
            if self.barcode is not None:
                raise ValueError('Send a scanned barcode or barcodes read off photos, not both')
            codes = []
            for raw in self.stack_barcodes:
                if raw is None:
                    codes.append(None)
                    continue
                if len(raw) > 40:
                    raise ValueError('That is not a barcode')
                try:
                    codes.append(gtin.parse(raw).code)
                except gtin.BadBarcode as e:
                    raise ValueError(str(e)) from None
            if any(codes) and self.mode != 'single':
                raise ValueError('Only a photo of one item takes a barcode; a shelf photo never does')
            found = [c for c in codes if c]
            if len(set(found)) != len(found):
                raise ValueError('A barcode goes with one stack')
            self.stack_barcodes = codes
        return self


class Confirm(BaseModel):
    """What the owner saves: one item per card or per selected grid row, as edited. Same rules as a hand-made item.
    A single card may also choose its main photo and add photos the AI did not read (uploaded with POST /api/photos)."""
    model_config = ConfigDict(extra='forbid')
    items: list[ItemCreate] = Field(min_length=1, max_length=100)
    main_photo_id: UUID | None = None
    extra_photo_ids: list[UUID] = Field(default_factory=list, max_length=MAX_EXTRA)
    # V4a: the card's photos with the Cut out switch on (the main one starts on). Queued for the cutout worker once the
    # item is saved; only photos that end up on that item are touched.
    cutout_photo_ids: list[UUID] = Field(default_factory=list, max_length=MAX_STACK + MAX_EXTRA)

    @model_validator(mode='after')
    def _one_item(self):
        if (self.main_photo_id or self.extra_photo_ids or self.cutout_photo_ids) and len(self.items) != 1:
            raise ValueError('Added photos, cutouts and a main photo go with one item')
        if len(set(self.extra_photo_ids)) != len(self.extra_photo_ids):
            raise ValueError('A photo is added twice')
        return self


def _job_photos(row: dict) -> list[dict]:
    """The photos the AI read for this job, in order. A group photo's items each get a copy of the one photo (linked
    to the job too); only the original is listed."""
    photos = sorted(row.get('photos') or [], key=lambda p: (p.get('position') or 0, p.get('created_at') or ''))
    return photos[:1] if row.get('mode') == 'group' else photos


def _barcode_hit(row: dict) -> dict | None:
    """P2: the shared release found by the barcode read off the photos, in the scan page's shape (release + card
    hints), so the card offers it the way the scan page does. None without one."""
    release = row.get('barcode_release')
    if not release or not row.get('barcode'):
        return None
    try:
        kind = gtin.parse(row['barcode']).kind
    except gtin.BadBarcode:
        return None
    return {'barcode': row['barcode'], 'release': _public_release(release), 'hints': hints(_product_of(release), kind)}


def _public(row: dict, urls: dict | None = None) -> dict:
    out = {k: v for k, v in row.items() if k not in ('photos', 'items', 'barcode_release')}
    out['barcode_hit'] = _barcode_hit(row)
    photos = _job_photos(row)
    out['photo_ids'] = [p['id'] for p in photos]
    out['photos'] = [{'id': p['id'], 'width': p.get('width'), 'height': p.get('height'), 'turn': p.get('turn') or 0,
                      'url': (urls or {}).get(p['storage_path']) if p.get('storage_path') else None,
                      'url_expires_in': SIGNED_URL_SECONDS} for p in photos]
    out['photo'] = next((p for p, raw in zip(out['photos'], photos) if raw.get('storage_path')), None)  # the main one
    out['items'] = row.get('items') or []
    if out.get('status') not in HAS_CARD:
        out['card'] = None
    return out


async def _with_urls(rows: list[dict], storage: Storage) -> list[dict]:
    """One signing call for every photo of every job, in order (a missing file just gets no URL)."""
    paths = [p['storage_path'] for r in rows for p in _job_photos(r) if p.get('storage_path')]
    urls = {}
    if paths:
        try:
            urls = await storage.sign(paths)
        except StorageError as e:  # the list is still useful without pictures
            logger.warning('Could not sign intake photo URLs: %s', e)
    return [_public(r, urls) for r in rows]


async def _job_row(db: Rest, job_id: UUID) -> dict:
    rows = await db.select('intake_jobs', {'select': COLUMNS, 'id': f'eq.{job_id}', **PHOTO_ORDER})
    if not rows:  # RLS hides other people's jobs, so theirs is a 404 too
        raise HTTPException(404, 'No such intake job')
    return rows[0]


async def _remove_files(storage: Storage, paths: list[str], why: str) -> None:
    if not paths:
        return
    try:
        await storage.remove(paths)
    except StorageError as e:
        logger.error('Orphaned photo copies %s (%s), and the cleanup failed too: %s', paths, why, e)


@router.post('/intake/jobs', status_code=201)
async def create_jobs(body: JobCreate, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """404 if a photo or the occasion is not yours (or does not exist), 409 if a photo is already on an item or in
    intake, 429 over the daily limit (counted in photos: a stack of 3 is 3). Nothing is created unless every photo is
    accepted. One job per photo, or per stack, in the order sent."""
    args = {'p_mode': body.mode}
    if body.stacks is not None:
        args['p_photo_ids'] = None
        args['p_stacks'] = [[str(p) for p in s] for s in body.stacks]
    else:
        args['p_photo_ids'] = [str(p) for p in body.photo_ids]
    if body.occasion_id:
        args['p_occasion_id'] = str(body.occasion_id)
    if body.barcode:
        args['p_barcode'] = body.barcode
    if body.stack_barcodes is not None and any(body.stack_barcodes):
        args['p_stack_barcodes'] = body.stack_barcodes
    created = await db.rpc('create_intake_jobs', args)
    ids = [r['id'] for r in created]
    rows = await db.select('intake_jobs', {'select': COLUMNS, 'id': f'in.({",".join(ids)})', **PHOTO_ORDER})
    order = {jid: n for n, jid in enumerate(ids)}
    return await _with_urls(sorted(rows, key=lambda r: order.get(r['id'], len(order))), storage)


@router.get('/intake/jobs')
async def list_jobs(status: Status | None = None, open: bool = False, limit: int = Query(50, ge=1, le=200),
                    db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """Newest first. `open=true`: only jobs still waiting on the worker or on you (queued, processing, needs review,
    failed). `card` is filled in once the worker has a proposal. `photos` lists the job's photos in order, each URL
    signed for an hour; `photo` is the first (main) one."""
    if status and open:
        raise HTTPException(422, 'Use status or open, not both')
    params = {'select': COLUMNS, 'order': 'created_at.desc,id.desc', 'limit': str(limit), **PHOTO_ORDER}
    if status:
        params['status'] = f'eq.{status}'
    elif open:
        params['status'] = f'in.({",".join(OPEN)})'
    return await _with_urls(await db.select('intake_jobs', params), storage)


@router.get('/intake/jobs/{job_id}')
async def get_job(job_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    return (await _with_urls([await _job_row(db, job_id)], storage))[0]


@router.post('/intake/jobs/{job_id}/confirm')
async def confirm_job(job_id: UUID, body: Confirm, request: Request, user: AuthUser = Depends(current_user),
                      db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """Saves the items and finishes the job. 409 (with the job and the items it already made) if it was confirmed
    already or is not ready; 422 if an item's category, occasion, person or parent is not yours. One item: every photo
    of the job goes onto it (`main_photo_id` first, else the job's first), then `extra_photo_ids` in order; an added
    photo that is not yours is a 404, one already on an item or in intake a 409. R1: an item's `full_price` fills its
    release's full price after the save, only if the release has none; that item's `full_price` in the reply says so."""
    job = await _job_row(db, job_id)
    if job['status'] == 'done':
        raise HTTPException(409, detail={'message': 'These items are already saved', 'job': _public(job)})
    if job['status'] not in ('needs_review', 'failed'):
        raise HTTPException(409, detail={'message': 'The AI has not finished reading this photo', 'job': _public(job)})

    # One copy of the photo for each item after the first, made before the transaction (Storage is not in it) and
    # removed again if the transaction does not commit.
    source = next((p for p in job.get('photos') or [] if p.get('item_id') is None), None)
    copies: list[dict] = []
    if source and len(body.items) > 1:
        copies = [{'id': str(cid), 'storage_path': f'{user.id}/{cid}.jpg'} for cid in (uuid4() for _ in body.items[1:])]
        gate = asyncio.Semaphore(COPY_AT_ONCE)

        async def one(c):
            async with gate:
                await storage.copy(source['storage_path'], c['storage_path'])

        results = await asyncio.gather(*(one(c) for c in copies), return_exceptions=True)
        if any(isinstance(r, BaseException) for r in results):
            made = [c['storage_path'] for c, r in zip(copies, results) if not isinstance(r, BaseException)]
            await _remove_files(storage, made, 'photo copy failed')
            first = next(r for r in results if isinstance(r, BaseException))
            logger.error('Could not copy the group photo for job %s: %s', job_id, first)
            raise HTTPException(502, detail={'message': 'Could not copy the photo for each item; nothing was saved, try again'})

    items = [i.confirm_row() for i in body.items]   # G1: each item's givers, from the user's card
    args = {'p_job_id': str(job_id), 'p_items': items, 'p_copies': copies}
    if body.main_photo_id:
        args['p_main_photo'] = str(body.main_photo_id)
    if body.extra_photo_ids:
        args['p_extra_photos'] = [str(p) for p in body.extra_photo_ids]
    try:
        created = await db.rpc('confirm_intake_job', args)
    except DbError as e:
        await _remove_files(storage, [c['storage_path'] for c in copies], 'confirm did not commit')
        code = e.body.get('code') if isinstance(e.body, dict) else None
        if code == 'PT409':  # lost a race with another tab, or the job changed since we read it
            raise HTTPException(409, detail={'message': e.body.get('message'), 'job': _public(await _job_row(db, job_id))}) from None
        if code == '23503' or (code == 'PT404' and e.body.get('details') in ('person', 'group')):
            raise HTTPException(422, detail={'message': 'An occasion, person, group or containing item is not yours or no longer exists'}) from None
        if code == 'PT422':   # G1: a giver pick set_item_givers() refused
            raise HTTPException(422, detail={'message': PLAIN.get(e.body.get('details')) or e.body.get('message')
                                             or "Those givers can't be saved."}) from None
        raise
    # V4a: the Cut out switches first, right after the commit, so nothing that can fail later (the full price, the
    # job's re-read) drops them.
    if body.cutout_photo_ids and created:
        await _want_cutouts(db, created[0]['id'], body.cutout_photo_ids)
    # The items come back in the order sent. The full price goes after the commit: the release is shared and the
    # item is already saved, so a failure here only leaves the release without one (the reply says so).
    for n, sent in enumerate(body.items[:len(created)]):
        created[n] = await with_full_price(request.app.state.http, created[n], sent.full_price)
    job_after = (await _with_urls([await _job_row(db, job_id)], storage))[0]
    return {'items': created, 'job': job_after}


async def _want_cutouts(db: Rest, item_id: str, photo_ids: list[UUID]) -> None:
    """V4a: turns the Cut out switch on for these photos, now on the saved item (the database queues them for the cutout
    worker). After the save, as the user, and only photos on that item. Best effort: the item is saved either way, and a
    switch that didn't take can be turned on in Edit; a failure is logged."""
    try:
        await db.update('photos', {'item_id': f'eq.{item_id}', 'id': f'in.({",".join(str(p) for p in photo_ids)})',
                                   'select': 'id'}, {'cutout_wanted': True})
    except DbError as e:
        logger.warning('Saved item %s but could not switch its cutouts on: %s', item_id, e)


@router.post('/intake/jobs/{job_id}/discard', status_code=204)
async def discard_job(job_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """Throws the card away and deletes its photo (file first, then the row, as photos.py does). The job row stays,
    marked discarded, so it still counts toward the daily limit. Discarding again finishes a half-done cleanup."""
    photos = await db.rpc('discard_intake_job', {'p_job_id': str(job_id)})
    if not photos:
        return Response(status_code=204)
    try:
        await storage.remove([p['storage_path'] for p in photos])
    except StorageError as e:
        logger.error('Discarded job %s but could not delete its photo file: %s', job_id, e)
        raise HTTPException(502, detail={'message': 'Discarded, but the photo could not be deleted; discard again to finish'}) from None
    await db.delete('photos', {'id': f'in.({",".join(p["photo_id"] for p in photos)})', 'item_id': 'is.null'})
    return Response(status_code=204)


@router.post('/intake/jobs/{job_id}/retry')
async def retry_job(job_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """A failed job back in the queue with fresh attempts; its photos (photo_count, so a stack of 3 is 3) count again
    toward the daily limit."""
    await db.rpc('retry_intake_job', {'p_job_id': str(job_id)})
    return (await _with_urls([await _job_row(db, job_id)], storage))[0]


class Reread(BaseModel):
    """"Add a photo and read again" (Ethan's check of batch U, 2026-12-09): 1 to 3 new photos, uploaded unattached with
    POST /api/photos, for a card the AI read from fewer than 4."""
    model_config = ConfigDict(extra='forbid')
    photo_ids: list[UUID] = Field(min_length=1, max_length=MAX_STACK - 1)

    @model_validator(mode='after')
    def _once(self):
        if len(set(self.photo_ids)) != len(self.photo_ids):
            raise ValueError('A photo is sent twice')
        return self


@router.post('/intake/jobs/{job_id}/reread')
async def reread_job(job_id: UUID, body: Reread, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The AI reads the card again from all its photos: the job's own (the main one first) and the new ones after them, up
    to 4. Only a waiting single card (needs review, or failed); the read counts toward the daily limit as a retry does
    (every photo again). The job goes back to the queue with its card cleared; the reply is the job as now. 404 for a job
    or photo that isn't mine, 409 for a card not waiting (saved, being read, a shelf photo) or a photo already used, 400
    past 4 photos (PostgREST's answer to 22023), 429 over the daily limit. reread_intake_job() in the database does every check, under the job's lock."""
    await db.rpc('reread_intake_job', {'p_job_id': str(job_id), 'p_photo_ids': [str(p) for p in body.photo_ids]})
    return (await _with_urls([await _job_row(db, job_id)], storage))[0]
