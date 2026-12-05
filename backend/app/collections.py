"""Collections (S14a): my own groups, nested at most two deep, and sharing one by link.

Every private call goes through the user's own token, so Row Level Security does the access check; the database's
nesting trigger refuses a third level and a loop, and this module turns its errors into plain words. The counts
(Subcollections, Things, Sets, every level below; Sets only the sets on my Sets tab) and the mosaic's four photos come
from one query, `collection_summaries()`. Covers (CK1) are up to four things from the collection or any collection below
it, kept in their own table and set only through `set_collection_covers()`.

The share page (`GET /api/shared/{token}`) needs no sign-in: it reads `get_shared_collection(token)` as the anon role,
which returns only catalog-safe fields, then signs the main photo of each thing that function listed, and no others,
for a few minutes (the service role reads those paths through `shared_collection_photos(token)`, which checks the
token again). A wrong token, a cleared one and one that never existed get the same answer.
"""
import logging
import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import db_for, storage_for
from .db import DbError, Rest, anon_db, service_db
from .storage import Storage, StorageError, service_storage

logger = logging.getLogger(__name__)
router = APIRouter()

MAX_NAME = 120
MAX_THINGS = 1000              # things picked in one go (New collection, Add things)
SHARED_PHOTO_SECONDS = 600     # a shared page's photos are signed for ten minutes
LINK_GONE = "This link doesn't work any more"
TOKEN_SHAPE = re.compile(r'^[A-Za-z0-9_-]{22,64}$')
THING_COLUMNS = ('name', 'category_id', 'release_id', 'condition_grade', 'sealed', 'created_at', 'added_at')
MAX_COVERS = 4

# What the database's refusals mean, in plain words (the trigger's own message says the same; these are the fallback).
REASONS = {
    'too_deep': 'Collections nest at most two deep, so this one can\'t go there.',
    'loop': 'A collection can\'t go inside itself, or inside a collection that is inside it.',
    'not_inside': 'A cover thing has to be in this collection or in a collection inside it.',
    'too_many': 'Pick at most four cover things.',
    'repeated': 'Pick each cover thing once.',
}


class CollectionCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=MAX_NAME)
    parent_id: UUID | None = None                                   # "Inside": nothing is the top level
    item_ids: list[UUID] = Field(default_factory=list, max_length=MAX_THINGS)


class CollectionUpdate(BaseModel):
    """Rename, or move (`parent_id`; an explicit null is the top level), one at a time. A move goes through
    move_collection(), which takes the owner's lock before any row (the database no longer lets parent_id be updated
    directly)."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=MAX_NAME)
    parent_id: UUID | None = None

    @model_validator(mode='after')
    def _something(self):
        if not self.model_fields_set:
            raise ValueError('nothing to update')
        if 'name' in self.model_fields_set and self.name is None:
            raise ValueError('name cannot be null')
        if self.model_fields_set >= {'name', 'parent_id'}:
            raise ValueError('rename and move one at a time')
        return self


class ItemIds(BaseModel):
    model_config = ConfigDict(extra='forbid')
    item_ids: list[UUID] = Field(min_length=1, max_length=MAX_THINGS)


class Covers(BaseModel):
    """Up to four things from the collection or any collection below it, in order; an empty list goes back to the four
    newest."""
    model_config = ConfigDict(extra='forbid')
    item_ids: list[UUID] = Field(max_length=MAX_COVERS)


def _refusal(e: DbError) -> HTTPException | None:
    """A database refusal the user can act on, in plain words; None for anything else (the app's handler takes it)."""
    body = e.body if isinstance(e.body, dict) else {}
    code, detail = body.get('code'), body.get('details')
    if code == 'PT422':
        return HTTPException(422, detail={'message': body.get('message') or REASONS.get(detail, 'That change can\'t be made.'),
                                          'reason': detail})
    if code == 'PT404':
        return HTTPException(404, detail={'message': 'That collection isn\'t there any more.'})
    if code == '23503':   # a parent or a thing that isn't mine (or is gone): the same-owner keys refuse it
        return HTTPException(404, detail={'message': 'That collection or thing isn\'t there any more.'})
    return None


async def _db(call):
    try:
        return await call
    except DbError as e:
        mapped = _refusal(e)
        if mapped:
            raise mapped from None
        raise


async def _sign(storage: Storage, paths: list[str], **kw) -> dict[str, str | None]:
    """Signed URLs, or none at all if storage is struggling: the page is still useful with tints."""
    try:
        return await storage.sign(sorted(set(p for p in paths if p)), **kw)
    except StorageError as e:
        logger.warning('Could not sign collection photo URLs: %s', e)
        return {}


def _summary(row: dict, urls: dict | None) -> dict:
    """A collection as the lists show it; the mosaic carries URLs (never storage paths) when `urls` is given."""
    out = {k: row[k] for k in ('id', 'name', 'parent_id', 'depth', 'created_at', 'updated_at', 'shared',
                               'subcollections', 'things', 'own_things', 'sets')}
    if urls is not None:
        out['mosaic'] = [{'item_id': i, 'name': n, 'url': urls.get(p) if p else None}
                         for i, n, p in zip(row['mosaic_item_ids'], row['mosaic_names'], row['mosaic_paths'])]
    return out


async def _summaries(db: Rest) -> list[dict]:
    return await db.rpc('collection_summaries', {})


async def collection_paths(db: Rest) -> dict[str, dict]:
    """Every collection of mine as {id, name, path}, the path being the way back up to it ([top, ..., parent]); from the
    one light select of the collections table (no counts or mosaics: the summaries function does far more than a path
    needs). A set's page and the item page name collections with it."""
    rows = await db.select('collections', {'select': 'id,name,parent_id'})
    by_id = {r['id']: r for r in rows}
    out = {}
    for r in rows:
        path, at = [], r['parent_id']
        while at and at in by_id and len(path) < 3:
            path.insert(0, {'id': at, 'name': by_id[at]['name']})
            at = by_id[at]['parent_id']
        out[r['id']] = {'id': r['id'], 'name': r['name'], 'path': path}
    return out


@router.get('/collections')
async def list_collections(scope: str = 'top', db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """`top` (the Collections page): the top-level collections with their counts and mosaics. `all` (the Inside and
    Move pickers): every collection with its depth and counts, no photos."""
    if scope not in ('top', 'all'):
        raise HTTPException(422, 'scope is top or all')
    rows = await _summaries(db)
    if scope == 'all':
        return [_summary(r, None) for r in rows]
    top = [r for r in rows if r['parent_id'] is None]
    urls = await _sign(storage, [p for r in top for p in r['mosaic_paths']])
    return [_summary(r, urls) for r in top]


@router.get('/items/{item_id}/collections')
async def item_collections(item_id: UUID, db: Rest = Depends(db_for)):
    """The collections one of my things is in, each with its full path (Anime and manga > Manga > Trigun), for the item
    page's In collections. Mine only (RLS); a thing that isn't mine or isn't there is 404."""
    if not await db.select('items', {'select': 'id', 'id': f'eq.{item_id}'}):
        raise HTTPException(404, detail={'message': "That item isn't there any more."})
    rows = await db.select('collection_items', {'select': 'collection_id', 'item_id': f'eq.{item_id}'})
    names = await collection_paths(db)
    found = [names[r['collection_id']] for r in rows if r['collection_id'] in names]
    return sorted(found, key=lambda c: ([*(p['name'].lower() for p in c['path']), c['name'].lower()], c['id']))


@router.get('/collections/{collection_id}')
async def get_collection(collection_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """One collection: its counts, the way back up (`path`, top first), the collections directly inside it with their
    mosaics, its own things (newest first) with their main photos, and its share link if it has one."""
    rows = await _summaries(db)
    by_id = {r['id']: r for r in rows}
    me = by_id.get(str(collection_id))
    if not me:
        raise HTTPException(404, detail={'message': 'That collection isn\'t there any more.'})
    path, at = [], me['parent_id']
    while at and at in by_id and len(path) < 3:
        path.insert(0, {'id': at, 'name': by_id[at]['name']})
        at = by_id[at]['parent_id']
    children = [r for r in rows if r['parent_id'] == me['id']]
    # Its own things with their main photo paths in one call (a body, not ids in a URL, however many it holds).
    own = await db.rpc('collection_things', {'p_collection_id': str(collection_id)})
    token = await db.select('collections', {'select': 'share_token', 'id': f'eq.{collection_id}'})
    urls = await _sign(storage, [p for r in [me, *children] for p in r['mosaic_paths']]
                       + [t['storage_path'] for t in own if t.get('storage_path')])
    things = [{'id': t['item_id'], **{k: t[k] for k in THING_COLUMNS},
               'photo_url': urls.get(t['storage_path']) if t.get('storage_path') else None} for t in own]
    share = token[0]['share_token'] if token else None
    return {
        'collection': _summary(me, urls),
        'path': path,
        'children': [_summary(r, urls) for r in children],
        'things': things,
        'share': {'token': share} if share else None,
    }


def place_words(paths: dict[str, dict], collection_id: str, place_id: str) -> list[str]:
    """Where a thing is, said from the collection being looked at: [] when it is in that collection itself, else the
    names below it down to the collection it is in (["Manga", "Trigun"] from Anime and manga)."""
    p = paths.get(place_id)
    if not p:
        return []
    names = [x['name'] for x in p['path']] + [p['name']]
    ids = [x['id'] for x in p['path']] + [p['id']]
    return names[ids.index(collection_id) + 1:] if collection_id in ids else names


@router.get('/collections/{collection_id}/inside')
async def collection_inside(collection_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """Every thing in this collection and the ones inside it, once each, newest first, for the cover sheet's tick list:
    {things: [{id, name, category_id, added_at, photo_url, cover_rank, places: [[names below this collection], ...]}]}.
    `places` says where it is ([] is this collection itself); `cover_rank` is its place among the covers (1 to 4) or
    null. Mine only (RLS): a collection that isn't mine is 404."""
    cid = str(collection_id)
    paths = await collection_paths(db)
    if cid not in paths:
        raise HTTPException(404, detail={'message': "That collection isn't there any more."})
    rows = await db.rpc('collection_inside', {'p_collection_id': cid})
    urls = await _sign(storage, [r['storage_path'] for r in rows if r.get('storage_path')])
    things: dict[str, dict] = {}
    for r in rows:
        t = things.setdefault(r['item_id'], {
            'id': r['item_id'], 'name': r['name'], 'category_id': r['category_id'], 'added_at': r['added_at'],
            'photo_url': urls.get(r['storage_path']) if r.get('storage_path') else None, 'cover_rank': r['cover_rank'],
            'places': []})
        t['places'].append(place_words(paths, cid, r['collection_id']))
    for t in things.values():   # this collection itself first, then by the names
        t['places'].sort(key=lambda p: (len(p) > 0, [n.lower() for n in p]))
    return {'things': list(things.values())}


@router.post('/collections', status_code=201)
async def create_collection(body: CollectionCreate, db: Rest = Depends(db_for)):
    new_id = await _db(db.rpc('create_collection', {
        'p_name': body.name, 'p_parent_id': str(body.parent_id) if body.parent_id else None,
        'p_item_ids': [str(i) for i in body.item_ids]}))
    return {'id': new_id}


@router.patch('/collections/{collection_id}')
async def update_collection(collection_id: UUID, body: CollectionUpdate, db: Rest = Depends(db_for)):
    values = body.model_dump(mode='json', exclude_unset=True)
    if 'parent_id' in values:
        await _db(db.rpc('move_collection', {'p_collection_id': str(collection_id), 'p_parent_id': values['parent_id']}))
        return {'id': str(collection_id), 'parent_id': values['parent_id']}
    rows = await _db(db.update('collections', {'id': f'eq.{collection_id}', 'select': 'id,name,parent_id,updated_at'}, values))
    if not rows:
        raise HTTPException(404, detail={'message': 'That collection isn\'t there any more.'})
    return rows[0]


@router.delete('/collections/{collection_id}', status_code=204)
async def delete_collection(collection_id: UUID, db: Rest = Depends(db_for)):
    """The collections inside it go too; the things in them are never deleted."""
    await _db(db.rpc('delete_collection', {'p_collection_id': str(collection_id)}))


@router.post('/collections/{collection_id}/items')
async def add_things(collection_id: UUID, body: ItemIds, db: Rest = Depends(db_for)):
    added = await _db(db.rpc('add_collection_items', {'p_collection_id': str(collection_id),
                                                      'p_item_ids': [str(i) for i in body.item_ids]}))
    return {'added': added}


@router.post('/collections/{collection_id}/items/remove')
async def remove_things(collection_id: UUID, body: ItemIds, db: Rest = Depends(db_for)):
    """Takes things out of this collection only; the things themselves are kept."""
    removed = await _db(db.rpc('remove_collection_items', {'p_collection_id': str(collection_id),
                                                           'p_item_ids': [str(i) for i in body.item_ids]}))
    return {'removed': removed}


@router.put('/collections/{collection_id}/covers', status_code=204)
async def set_covers(collection_id: UUID, body: Covers, db: Rest = Depends(db_for)):
    await _db(db.rpc('set_collection_covers', {'p_collection_id': str(collection_id),
                                               'p_item_ids': [str(i) for i in body.item_ids]}))


@router.post('/collections/{collection_id}/share')
async def share(collection_id: UUID, db: Rest = Depends(db_for)):
    """Makes the link (or keeps the one it has). The page is /s/<token>."""
    token = await _db(db.rpc('share_collection', {'p_collection_id': str(collection_id)}))
    return {'token': token}


@router.delete('/collections/{collection_id}/share', status_code=204)
async def stop_sharing(collection_id: UUID, db: Rest = Depends(db_for)):
    """Clears the token: the old link stops working at once."""
    rows = await db.update('collections', {'id': f'eq.{collection_id}', 'select': 'id'}, {'share_token': None})
    if not rows:
        raise HTTPException(404, detail={'message': 'That collection isn\'t there any more.'})


# ---- The share page: no sign-in --------------------------------------------------------------------------------

def _gone() -> HTTPException:
    return HTTPException(404, detail={'message': LINK_GONE})


@router.get('/shared/{token}')
async def shared_collection(token: str, request: Request, response: Response):
    """A shared collection, read-only: its name, its things, and each collection inside it as a group (in order,
    each followed by the ones inside it). Catalog-safe fields only, and a photo URL good for ten minutes."""
    response.headers['Cache-Control'] = 'no-store'
    if not TOKEN_SHAPE.match(token):
        raise _gone()
    http = request.app.state.http
    rows = await anon_db(http).rpc('get_shared_collection', {'p_token': token})
    if not rows:
        raise _gone()
    listed = {r['item_id'] for r in rows if r['item_id']}
    urls: dict[str, str | None] = {}
    if listed:
        try:
            photos = await service_db(http).rpc('shared_collection_photos', {'p_token': token})
            paths = {p['item_id']: p['storage_path'] for p in photos if p['item_id'] in listed}
            signed = await _sign(service_storage(http), list(paths.values()), expires_in=SHARED_PHOTO_SECONDS)
            urls = {i: signed.get(p) for i, p in paths.items()}
        except DbError as e:   # the page still opens, with tints
            logger.warning('Could not read shared photo paths: %s', e)

    groups: dict[str, dict] = {}
    for r in rows:
        g = groups.setdefault(r['collection_id'], {'id': r['collection_id'], 'name': r['collection_name'],
                                                   'parent_id': r['parent_id'], 'depth': r['depth'], 'things': []})
        if r['item_id']:
            g['things'].append({
                'id': r['item_id'], 'name': r['item_name'], 'category': r['category'],
                'release_title': r['release_title'], 'edition': r['edition'], 'format': r['format'],
                'condition_grade': r['condition_grade'], 'sealed': r['sealed'], 'photo_url': urls.get(r['item_id']),
            })
    root = next(g for g in groups.values() if g['depth'] == 0)
    ordered = []
    for child in (g for g in groups.values() if g['depth'] == 1):
        ordered.append(child)
        ordered.extend(g for g in groups.values() if g['depth'] == 2 and g['parent_id'] == child['id'])
    return {'name': root['name'], 'things': root['things'],
            'groups': [{k: g[k] for k in ('id', 'name', 'parent_id', 'depth', 'things')} for g in ordered]}
