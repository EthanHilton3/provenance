"""Collections (S14a): my own groups, nested at most two deep, and sharing one by link.

Every private call goes through the user's own token, so Row Level Security does the access check; the database's
nesting trigger refuses a third level and a loop, and this module turns its errors into plain words. The counts
(Collections inside, Things, Sets, every level below; Sets only the sets on my Sets tab) and the mosaic's four photos come
from one query, `collection_summaries()`. Covers (CK1) are up to four things from the collection or any collection below
it, kept in their own table and set only through `set_collection_covers()`.

An uploaded cover (CK3) is one photo per collection, cleaned as an item photo is (images.py) and kept in the owner's own
folder of the private bucket (`<owner>/covers/<uuid>.jpg`); while it is set it fills the tile in place of the mosaic.

The share page (`GET /api/shared/{token}` and `/api/shared/{token}/{collection id}`, CK3) needs no sign-in and is laid
out like a collection's page. It reads `shared_collection_tree(token, id)` as the anon role, which returns only
catalog-safe fields for the tree under the shared collection (and nothing if the id isn't in it), then signs, for a few
minutes, the main photos of the things that function returned under the collection being shown and the uploaded covers
of the collections inside it, and no others (the service role reads those paths through `shared_collection_photos` and
`shared_collection_covers`, which check the token again). A wrong token, a cleared one, one that never existed and a
collection outside the link all get the same answer.
"""
import logging
import re
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import AuthUser, current_user, db_for, storage_for
from .db import DbError, Rest, anon_db, service_db
from .photos import look_fields, photo_looks, read_clean, store_file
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
    'cover_path': 'That file can\'t be a cover photo.',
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


def _summary(row: dict, urls: dict | None, looks: dict | None = None) -> dict:
    """A collection as the lists show it; the mosaic carries URLs (never storage paths) when `urls` is given, each with
    its photo's turn (U3: 0, 90, 180 or 270) and, V4a, its cutout and framing when it has them (photos.look_fields).
    An uploaded cover is a file of its own, never turned."""
    out = {k: row[k] for k in ('id', 'name', 'parent_id', 'depth', 'created_at', 'updated_at', 'shared',
                               'subcollections', 'things', 'own_things', 'sets')}
    out['has_cover'] = bool(row.get('cover_path'))
    if urls is not None:
        looks = looks or {}
        out['mosaic'] = [{'item_id': i, 'name': n, 'url': urls.get(p) if p else None,
                          'turn': (looks.get(p) or {}).get('turn', 0), **look_fields(looks.get(p), '')}
                         for i, n, p in zip(row['mosaic_item_ids'], row['mosaic_names'], row['mosaic_paths'])]
        out['cover_url'] = urls.get(row['cover_path']) if row.get('cover_path') else None
    return out


def _pictures(rows: list[dict]) -> list[str]:
    """The paths a collection tile may show: its uploaded cover and its mosaic's photos."""
    return [p for r in rows for p in [r.get('cover_path'), *r['mosaic_paths']] if p]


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
    urls = await _sign(storage, _pictures(top))
    looks = await photo_looks(db, storage, [p for r in top for p in r['mosaic_paths']])
    return [_summary(r, urls, looks) for r in top]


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
    urls = await _sign(storage, _pictures([me, *children]) + [t['storage_path'] for t in own if t.get('storage_path')])
    looks = await photo_looks(db, storage, [p for r in (me, *children) for p in r['mosaic_paths']] + [t.get('storage_path') for t in own])
    things = [{'id': t['item_id'], **{k: t[k] for k in THING_COLUMNS},
               'photo_url': urls.get(t['storage_path']) if t.get('storage_path') else None,
               'photo_turn': (looks.get(t.get('storage_path')) or {}).get('turn', 0),
               **look_fields(looks.get(t.get('storage_path')))} for t in own]
    share = token[0]['share_token'] if token else None
    return {
        'collection': _summary(me, urls, looks),
        'path': path,
        'children': [_summary(r, urls, looks) for r in children],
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
    looks = await photo_looks(db, storage, [r.get('storage_path') for r in rows])
    things: dict[str, dict] = {}
    for r in rows:
        look = looks.get(r.get('storage_path'))
        t = things.setdefault(r['item_id'], {
            'id': r['item_id'], 'name': r['name'], 'category_id': r['category_id'], 'added_at': r['added_at'],
            'photo_url': urls.get(r['storage_path']) if r.get('storage_path') else None,
            'photo_turn': (look or {}).get('turn', 0), **look_fields(look), 'cover_rank': r['cover_rank'],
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


async def _discard_covers(storage: Storage, paths: list[str]) -> None:
    """Deletes uploaded cover files whose rows have already let go of them. Loud if it fails, never an error for the
    user: the change they asked for is made, and an orphaned file in their own folder costs only storage."""
    if not paths:
        return
    try:
        await storage.remove(paths)
    except StorageError as e:
        logger.error('Orphaned cover photo files %s (their collections let go of them; the delete failed): %s', paths, e)


@router.delete('/collections/{collection_id}', status_code=204)
async def delete_collection(collection_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The collections inside it go too; the things in them are never deleted. Their uploaded covers' files go after
    the rows (the database can't reach the bucket): the ones delete_collection() says it deleted, and no others."""
    # The function reads the covers of exactly the rows it deletes, under the owner's lock (CK3 review 2).
    paths = await _db(db.rpc('delete_collection', {'p_collection_id': str(collection_id)}))
    await _discard_covers(storage, [p for p in (paths or []) if p])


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


@router.post('/collections/{collection_id}/cover-photo', status_code=201)
async def upload_cover_photo(collection_id: UUID, file: UploadFile, user: AuthUser = Depends(current_user),
                             db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """An uploaded cover (CK3): cleaned as an item photo is (upright, at most 2048 px, JPEG, no EXIF or GPS), stored in
    my own folder, and set on the collection in place of the one it had (whose file is then deleted). The file goes up
    first; if the collection refuses it (not mine, gone), the new file is deleted again. Returns its signed URL."""
    photo = await read_clean(file)
    path = f'{user.id}/covers/{uuid4()}.jpg'
    await store_file(storage, path, photo.jpeg)
    try:
        old = await _db(db.rpc('set_collection_cover_photo', {'p_collection_id': str(collection_id), 'p_path': path}))
    except Exception:
        await _discard_covers(storage, [path])
        raise
    await _discard_covers(storage, [old] if old else [])
    urls = await _sign(storage, [path])
    return {'cover_url': urls.get(path)}


@router.delete('/collections/{collection_id}/cover-photo', status_code=204)
async def remove_cover_photo(collection_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """Takes the uploaded cover off; the chosen things (or the newest four) show again. Its file is deleted after."""
    old = await _db(db.rpc('set_collection_cover_photo', {'p_collection_id': str(collection_id), 'p_path': None}))
    await _discard_covers(storage, [old] if old else [])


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


SHARED_THING = ('category', 'release_title', 'edition', 'format', 'condition_grade', 'sealed', 'newest_rank')


async def _shared(request: Request, response: Response, token: str, collection_id: str | None) -> dict:
    response.headers['Cache-Control'] = 'no-store'
    if not TOKEN_SHAPE.match(token):
        raise _gone()
    http = request.app.state.http
    rows = await anon_db(http).rpc('shared_collection_tree', {'p_token': token, 'p_collection_id': collection_id})
    if not rows:
        raise _gone()

    # The tree, each collection with its own things in the function's order (newest first).
    nodes: dict[str, dict] = {}
    facts: dict[str, dict] = {}
    for r in rows:
        n = nodes.setdefault(r['collection_id'], {
            'id': r['collection_id'], 'name': r['collection_name'], 'parent_id': r['parent_id'], 'depth': r['depth'],
            'has_cover': r['has_cover'], 'sets': r['sets'], 'mosaic_item_ids': r['mosaic_item_ids'] or [], 'own': []})
        if r['item_id']:
            n['own'].append(r['item_id'])
            # No times go out (CK3 review 1): `newest_rank` (1 the newest, one per thing over the tree) orders them.
            facts.setdefault(r['item_id'], {'id': r['item_id'], 'name': r['item_name'], **{k: r[k] for k in SHARED_THING}})
    root = next(n for n in nodes.values() if n['depth'] == 0)
    me = nodes.get(collection_id) if collection_id else root
    if me is None:                     # the function checks this too; never show the wrong collection
        raise _gone()

    def kids(cid):
        return [n for n in nodes.values() if n['parent_id'] == cid]

    def below(cid):                    # it and every collection below it, in tree order
        out = [nodes[cid]]
        for k in kids(cid):
            out.extend(below(k['id']))
        return out

    def path_to(cid):                  # the names from just under `me` down to `cid` ([] is `me` itself)
        names = []
        at = nodes[cid]
        while at['id'] != me['id']:
            names.insert(0, at['name'])
            at = nodes[at['parent_id']]
        return names

    mine = below(me['id'])
    shown_items = {i for n in mine for i in n['own']}
    children = kids(me['id'])

    # Sign only the photos of things shown here (all of them returned by the function) and the children's covers.
    item_urls: dict[str, str | None] = {}
    item_turns: dict[str, int] = {}
    item_looks: dict[str, dict | None] = {}
    cover_urls: dict[str, str | None] = {}
    service = service_db(http)
    try:
        photos = await service.rpc('shared_collection_photos', {'p_token': token}) if shown_items else []
        paths = {p['item_id']: p['storage_path'] for p in photos if p['item_id'] in shown_items}
        child_ids = {k['id'] for k in children if k['has_cover']}
        covers = await service.rpc('shared_collection_covers', {'p_token': token}) if child_ids else []
        cover_paths = {c['collection_id']: c['storage_path'] for c in covers if c['collection_id'] in child_ids}
        signed = await _sign(service_storage(http), [*paths.values(), *cover_paths.values()], expires_in=SHARED_PHOTO_SECONDS)
        item_urls = {i: signed.get(p) for i, p in paths.items()}
        cover_urls = {c: signed.get(p) for c, p in cover_paths.items()}
        # U3: only the shared things' photos are asked for. V4a: and their cutouts, which a shared link shows as the
        # owner's tiles do: a cutout is the same photo of the same thing with less in it (no room, no table), and its
        # framing is only how the tile is drawn. Nothing about the photo row beyond that goes out.
        looked = await photo_looks(service, service_storage(http), list(paths.values()), expires_in=SHARED_PHOTO_SECONDS)
        item_looks = {i: looked.get(p) for i, p in paths.items()}
        item_turns = {i: (look or {}).get('turn', 0) for i, look in item_looks.items()}
    except DbError as e:               # the page still opens, with tints
        logger.warning('Could not read shared photo paths: %s', e)

    def thing(item_id):
        return {**facts[item_id], 'photo_url': item_urls.get(item_id), 'photo_turn': item_turns.get(item_id, 0),
                **look_fields(item_looks.get(item_id))}

    def counts(n):
        sub = below(n['id'])
        return {'subcollections': len(sub) - 1, 'things': len({i for x in sub for i in x['own']}), 'sets': n['sets']}

    inside: dict[str, dict] = {}
    for n in mine:
        for item_id in n['own']:
            t = inside.get(item_id)
            if t is None:
                t = inside[item_id] = {**thing(item_id), 'places': []}
            t['places'].append(path_to(n['id']))
    for t in inside.values():          # this collection itself first, then by the names
        t['places'].sort(key=lambda p: (len(p) > 0, [x.lower() for x in p]))

    trail = []                         # the way back up inside the link: the shared collection down to the parent
    at = me
    while at['parent_id']:
        at = nodes[at['parent_id']]
        trail.insert(0, {'id': at['id'], 'name': at['name']})
    return {
        'root_id': root['id'],
        'collection': {'id': me['id'], 'name': me['name'], **counts(me)},
        'path': trail,
        'children': [{'id': k['id'], 'name': k['name'], **counts(k), 'cover_url': cover_urls.get(k['id']),
                      'mosaic': [{'item_id': i, 'name': facts[i]['name'], 'url': item_urls.get(i),
                                  'turn': item_turns.get(i, 0), **look_fields(item_looks.get(i), '')}
                                 for i in k['mosaic_item_ids'] if i in facts]}
                     for k in children],
        'things': [thing(i) for i in me['own']],
        'inside': list(inside.values()),
    }


@router.get('/shared/{token}')
async def shared_collection(token: str, request: Request, response: Response):
    """A shared collection, read-only, laid out like a collection's page: its counts, the collections directly inside it
    (tiles with their covers), its own things and everything inside it. Catalog-safe fields only, photos signed for ten
    minutes."""
    return await _shared(request, response, token, None)


@router.get('/shared/{token}/{collection_id}')
async def shared_collection_inside(token: str, collection_id: str, request: Request, response: Response):
    """A collection inside a shared one, opened from its tile (`/s/<token>/<id>`). An id that isn't in the link's tree
    gets the same answer as a wrong link."""
    try:
        cid = str(UUID(collection_id))
    except ValueError:
        response.headers['Cache-Control'] = 'no-store'
        raise _gone() from None
    return await _shared(request, response, token, cid)
