"""Sets (S15a): my Sets tab, finding a ready-made checklist, and making my own.

A set someone makes is private (Ethan, 2026-12-04): only its owner reads or writes it, and its pieces are names, never
new shared works (F7's rule). Ready-made checklists are catalog sets (owner null), read by every signed-in user and
written only by the service role. The sets on my tab are `user_sets`; my own set is on it from the start.

* GET /api/sets: every set on my tab with its progress (total, have, still need, done %) and three mosaic photos,
  from one query, set_progress(), under RLS. "Have" counts a piece whose work any of my items holds (AO's
  works_i_own()) or a piece I filled by hand with one of my things, each piece once.
* POST /api/sets/find: catalog sets by name (find_catalog_sets(), as the user) and TMDB collections through the catalog
  service (its cache, its budget, its per-user limits; films only). Each result has its name and how many pieces. A
  collection that is already a catalog set is offered as that set.
* POST /api/sets/add: a catalog set onto my tab, or a TMDB collection: made into a catalog set once, server-side
  (catalog_set_from_collection(), service role, keyed by the collection's id, so two people at once get one set), its
  films as shared works the way F5 makes them (the catalog's facts, never the client's), then put on my tab.
* POST /api/sets: make my own: a name and pieces in order, each a name, some filled with things I own, in one
  transaction (create_private_set()). Another user's things can never fill my pieces (same-owner keys).

The words typed (a set's name, a piece's name, a search) are data: stored as text or compared, never followed.
"""
import asyncio
import logging
import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import AuthUser, current_user, db_for, storage_for
from .catalog import Catalog, Unavailable
from .collections import _sign, collection_paths
from .photos import _framing, look_fields, photo_turns
from .config import get_settings
from .db import DbError, Rest, service_db, user_db
from .releases import catalog_fact, works_of_facts
from .storage import Storage

logger = logging.getLogger(__name__)
router = APIRouter()

MAX_NAME = 120
MAX_PIECE_NAME = 200
MAX_PIECES = 500
FIND_LIMIT = 10            # catalog sets from the database
FIND_COLLECTIONS = 3       # TMDB collections read for their films (each one TMDB call the first time, then cached)
MIN_CATALOG_QUERY = 3      # shorter searches look only at the database's catalog sets
COLLECTION_REF = re.compile(r'^tmdb_collection:([0-9]{1,12})$')
SET_FIELDS = ('id', 'name', 'mine', 'source', 'added_at', 'total', 'have', 'need', 'done')


class Find(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    query: str = Field(min_length=1, max_length=200)


class Add(BaseModel):
    """A catalog set already made (`set_id`), or a TMDB collection (`ref`, tmdb_collection:<id>)."""
    model_config = ConfigDict(extra='forbid')
    set_id: UUID | None = None
    ref: str | None = Field(default=None, max_length=40)

    @model_validator(mode='after')
    def _one(self):
        if (self.set_id is None) == (self.ref is None):
            raise ValueError('Send a set or a catalog collection')
        if self.ref is not None and not COLLECTION_REF.match(self.ref):
            raise ValueError('Not a catalog collection')
        return self


class Piece(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=MAX_PIECE_NAME)
    item_id: UUID | None = None   # one of my things fills it


class SetCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=MAX_NAME)
    pieces: list[Piece] = Field(min_length=1, max_length=MAX_PIECES)


def _refusal(e: DbError) -> HTTPException | None:
    body = e.body if isinstance(e.body, dict) else {}
    code = body.get('code')
    if code == 'PT422':
        return HTTPException(422, detail={'message': body.get('message') or "That set can't be made.",
                                          'reason': body.get('details')})
    if code == 'PT404':
        return HTTPException(404, detail={'message': "That set isn't there any more."})
    if code == '23503':   # a thing that isn't mine (or is gone): the same-owner key refuses it
        return HTTPException(404, detail={'message': "One of those things isn't there any more."})
    return None


async def _db(call):
    try:
        return await call
    except DbError as e:
        mapped = _refusal(e)
        if mapped:
            raise mapped from None
        raise


def _set(row: dict, urls: dict, turns: dict | None = None) -> dict:
    return {**{k: row[k] for k in SET_FIELDS},
            'mosaic': [{'item_id': i, 'name': n, 'url': urls.get(p) if p else None, 'turn': (turns or {}).get(p, 0)}
                       for i, n, p in zip(row['mosaic_item_ids'], row['mosaic_names'], row['mosaic_paths'])]}


@router.get('/sets')
async def list_sets(db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The sets on my tab, newest on it first, each with its progress and a signed mosaic (never storage paths)."""
    rows = await db.rpc('set_progress', {'p_set_ids': None})
    urls = await _sign(storage, [p for r in rows for p in r['mosaic_paths']])
    turns = await photo_turns(db, [p for r in rows for p in r['mosaic_paths']])
    return [_set(r, urls, turns) for r in rows]


def _catalog_result(r: dict) -> dict:
    return {'kind': 'set', 'id': r['id'], 'ref': f"{r['source']}:{r['external_id']}" if r.get('source') else None,
            'name': r['name'], 'pieces': r['pieces'], 'on_tab': r['on_tab'],
            'source': 'tmdb' if r.get('source') == 'tmdb_collection' else 'catalog'}


@router.post('/sets/find')
async def find(body: Find, request: Request, user: AuthUser = Depends(current_user)):
    """{results: [...], status: ok | unavailable, message}. A result is {kind: set, id, name, pieces, on_tab, source}
    (a catalog set, maybe made from a TMDB collection) or {kind: collection, ref, name, pieces, source: tmdb} (a TMDB
    collection nobody has added yet: adding it makes the set). Catalog sets first. If the film catalog can't be asked,
    the catalog sets still come back, with status unavailable and a message."""
    http, settings = request.app.state.http, get_settings()
    db = user_db(http, user.token)
    found = await db.rpc('find_catalog_sets', {'p_query': body.query, 'p_limit': FIND_LIMIT, 'p_external_ids': None})
    results = [_catalog_result(r) for r in found]
    status, message = 'ok', None
    if len(body.query) >= MIN_CATALOG_QUERY:
        catalog = Catalog(service_db(http), http, settings, user.id)
        try:
            collections = (await catalog.collections(body.query))[:FIND_COLLECTIONS]
        except Unavailable:
            status, message = 'unavailable', "The film catalog can't be reached right now; try again in a minute."
            collections = []
        made = {}
        if collections:   # ones already made into catalog sets are offered as those sets
            ids = [c.ref.split(':', 1)[1] for c in collections]
            rows = await db.rpc('find_catalog_sets', {'p_query': '', 'p_limit': FIND_COLLECTIONS, 'p_external_ids': ids})
            made = {r['external_id']: r for r in rows}
        shown = {r['id'] for r in results}
        for c in collections:
            ident = c.ref.split(':', 1)[1]
            if ident in made:
                if made[ident]['id'] not in shown:
                    results.append(_catalog_result(made[ident]))
                    shown.add(made[ident]['id'])
                continue
            try:
                fact = await catalog.work(c.ref)
            except LookupError:   # gone from TMDB, or no film of it out yet
                continue
            except Unavailable:
                status, message = 'unavailable', "The film catalog can't be reached right now; try again in a minute."
                continue
            parts = fact.get('parts') or []
            if parts:   # a collection with no films out yet has nothing to collect
                results.append({'kind': 'collection', 'id': None, 'ref': c.ref, 'name': fact['title'],
                                'pieces': len(parts), 'on_tab': False, 'source': 'tmdb'})
    return {'results': results, 'status': status, 'message': message}


@router.post('/sets/add')
async def add(body: Add, request: Request, user: AuthUser = Depends(current_user)):
    """Puts a catalog set on my tab: {set_id, added (false if it was there already), created (a TMDB collection made
    into a catalog set by this call)}."""
    http, settings = request.app.state.http, get_settings()
    db = user_db(http, user.token)
    created = False
    if body.set_id:
        set_id = str(body.set_id)
    else:
        svc = service_db(http)
        ident = COLLECTION_REF.match(body.ref).group(1)
        rows = await svc.select('sets', {'select': 'id', 'source': 'eq.tmdb_collection', 'external_id': f'eq.{ident}'})
        if rows:
            set_id = rows[0]['id']
        else:
            fact = await catalog_fact(Catalog(svc, http, settings, user.id), body.ref)
            parts = fact.get('parts') or []
            if fact.get('kind') != 'collection' or not parts:
                raise HTTPException(422, detail={'message': 'That collection has no films in the catalog yet.'})
            # Each film found or made by its tmdb_movie id, exactly as a box set's films are (F5): the set's pieces are
            # then the very works a box links, so "have" counts the films I own (CK1).
            works = await works_of_facts(svc, parts, user)
            out = await svc.rpc('catalog_set_from_collection', {
                'p_source': 'tmdb_collection', 'p_external_id': ident, 'p_name': fact['title'],
                'p_work_ids': list(dict.fromkeys(w['id'] for w in works))})
            set_id, created = out['set_id'], out['created']
    added = await _db(db.rpc('add_to_my_sets', {'p_set_id': set_id}))
    return {'set_id': set_id, 'added': added, 'created': created}


@router.post('/sets', status_code=201)
async def create(body: SetCreate, db: Rest = Depends(db_for)):
    """Make my own set: private, its pieces names in order (numbered 1, 2, 3...), some filled with my things."""
    pieces = [{'name': p.name, **({'item_id': str(p.item_id)} if p.item_id else {})} for p in body.pieces]
    new_id = await _db(db.rpc('create_private_set', {'p_name': body.name, 'p_pieces': pieces}))
    return {'id': new_id}


# ---- A set's page (S15b) ----------------------------------------------------------------------------------------
#
# Everything below runs as the user, so Row Level Security does the access check: a private set, its fills and my
# things are mine alone. Nothing here sends a list of ids in a URL: a set's pieces, the things that hold them and the
# collections those things are in come from nested selects keyed by the one set id.

# A photo as a tile shows it: its turn (U3), and V4a's cutout (shown when wanted and done) and framing.
PHOTO_LOOK = ('photos(storage_path,position,turn,created_at,cutout_wanted,cutout_status,cutout_path,'
              'cutout_zoom,cutout_x,cutout_y,taken_zoom,taken_x,taken_y)')
PIECES_SELECT = ('position,name,work_id,works(title,release_works(releases(items(id,name,category_id,created_at,'
                 f'{PHOTO_LOOK},collection_items(collection_id)))))')
FILLS_SELECT = (f'position,item_id,items(id,name,category_id,created_at,{PHOTO_LOOK},'
                'collection_items(collection_id))')


class PieceFill(BaseModel):
    """One of my things fills a piece; null empties it (a piece a thing of mine holds by its film stays held)."""
    model_config = ConfigDict(extra='forbid')
    item_id: UUID | None


class Rename(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=MAX_NAME)


def _first_photo(item: dict) -> dict | None:
    """An item's main photo is its first (P1): by position, then by when it was added."""
    photos = sorted(item.get('photos') or [], key=lambda p: (p['position'], p['created_at']))
    return photos[0] if photos else None


def _main_photo(item: dict) -> str | None:
    first = _first_photo(item)
    return first['storage_path'] if first else None


def _held_by(member: dict) -> list[dict]:
    """My things that hold a piece through its film: the film's releases that my items are of (RLS leaves only mine)."""
    work = member.get('works') or {}
    return [i for rw in work.get('release_works') or [] for i in (rw.get('releases') or {}).get('items') or []]


def piece_things(members: list[dict], fills: list[dict]) -> list[dict]:
    """Each piece with the things that hold it: {position, name, work_id, filled, things, all_things}. A piece I filled
    by hand is held by that thing (`things`: it alone); otherwise by the things of its film, the earliest saved first.
    `all_things` is every thing that holds it either way (for the collections line). The same thing may hold several
    pieces (a box)."""
    filled = {f['position']: f['items'] for f in fills if f.get('items')}
    out = []
    for m in sorted(members, key=lambda m: m['position']):
        work = m.get('works') or {}
        by_film = {i['id']: i for i in _held_by(m)}
        hand = filled.get(m['position'])
        things = [hand] if hand else sorted(by_film.values(), key=lambda i: (i['created_at'], i['id']))
        out.append({'position': m['position'], 'name': m.get('name') or work.get('title') or f"Piece {m['position']}",
                    'work_id': m.get('work_id'), 'filled': bool(hand), 'things': things,
                    'all_things': ([hand] if hand else []) + list(by_film.values())})
    return out


def _in_collections(things: list[dict], names: dict[str, dict]) -> list[dict]:
    ids = []
    for t in things:
        for ci in t.get('collection_items') or []:
            if ci['collection_id'] not in ids and ci['collection_id'] in names:
                ids.append(ci['collection_id'])
    return sorted((names[i] for i in ids), key=lambda c: (c['name'].lower(), c['id']))


def _shown_cutout(photo: dict | None) -> str | None:
    """V4a: the main photo's cutout file, when it is wanted and done (as photo_turns() in the database decides)."""
    if photo and photo.get('cutout_wanted') and photo.get('cutout_status') == 'done':
        return photo.get('cutout_path')
    return None


def _thing(item: dict, urls: dict) -> dict:
    first = _first_photo(item)
    path = first['storage_path'] if first else None
    cutout = _shown_cutout(first)
    look = None
    if first:
        cutout_url = urls.get(cutout) if cutout else None
        look = {'cutout_url': cutout_url,
                'cutout_framing': _framing(first.get('cutout_zoom'), first.get('cutout_x'), first.get('cutout_y')) if cutout_url else None,
                'framing': _framing(first.get('taken_zoom'), first.get('taken_x'), first.get('taken_y'))}
    return {'id': item['id'], 'name': item['name'], 'category_id': item['category_id'],
            'photo_url': urls.get(path) if path else None, 'photo_turn': (first or {}).get('turn') or 0,
            **look_fields(look)}


@router.get('/sets/{set_id}')
async def get_set(set_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """A set on my tab, with its pieces in number order: {set, pieces, collections}. Each piece is {position, name,
    work_id, state: have | missing, filled (by hand), thing: {id, name, category_id, photo_url} | null}; `thing` is the
    one of my things that holds it (a hand fill first, else the earliest saved of that film's). `collections` are mine
    that any of those things is in, each with its path. Have, still need and done come from set_progress(), the same
    numbers as the Sets tab. A set that isn't on my tab (or isn't mine to see) is 404."""
    rows = await db.rpc('set_progress', {'p_set_ids': [str(set_id)]})
    if not rows:
        raise HTTPException(404, detail={'message': "That set isn't on your Sets tab."})
    members = await db.select('set_members', {'select': PIECES_SELECT, 'set_id': f'eq.{set_id}', 'order': 'position.asc'})
    fills = await db.select('set_piece_items', {'select': FILLS_SELECT, 'set_id': f'eq.{set_id}'})
    pieces = piece_things(members, fills)
    names = await collection_paths(db)
    paths = [_main_photo(pc['things'][0]) for pc in pieces if pc['things']]   # only the copy each tile shows
    cutouts = [_shown_cutout(_first_photo(pc['things'][0])) for pc in pieces if pc['things']]   # V4a, in the same call
    urls = await _sign(storage, paths + [c for c in cutouts if c])
    held = {t['id']: t for pc in pieces for t in pc['all_things']}.values()
    return {
        'set': {k: rows[0][k] for k in SET_FIELDS},
        'pieces': [{'position': pc['position'], 'name': pc['name'], 'work_id': pc['work_id'],
                    'state': 'have' if pc['things'] else 'missing', 'filled': pc['filled'],
                    'thing': _thing(pc['things'][0], urls) if pc['things'] else None} for pc in pieces],
        'collections': _in_collections(list(held), names),
    }


@router.patch('/sets/{set_id}')
async def rename_set(set_id: UUID, body: Rename, db: Rest = Depends(db_for)):
    """Renames my own set. A catalog set (or someone else's) is 404: RLS lets only the owner update it."""
    rows = await _db(db.update('sets', {'id': f'eq.{set_id}', 'select': 'id,name'}, {'name': body.name}))
    if not rows:
        raise HTTPException(404, detail={'message': "That set isn't yours to rename."})
    return rows[0]


@router.delete('/sets/{set_id}', status_code=204)
async def delete_set(set_id: UUID, db: Rest = Depends(db_for)):
    """Deletes my own set with its pieces and fills; the things I filled it with are kept."""
    rows = await _db(db.delete('sets', {'id': f'eq.{set_id}', 'select': 'id'}))
    if not rows:
        raise HTTPException(404, detail={'message': "That set isn't yours to delete."})


@router.delete('/sets/{set_id}/tab', status_code=204)
async def remove_from_my_sets(set_id: UUID, db: Rest = Depends(db_for)):
    """Takes a catalog set off my tab (with the pieces I filled by hand). My own set is deleted instead (404 here)."""
    rows = await _db(db.delete('user_sets', {'set_id': f'eq.{set_id}', 'select': 'set_id'}))
    if not rows:
        raise HTTPException(404, detail={'message': "That set isn't a ready-made one on your tab."})


@router.put('/sets/{set_id}/pieces/{position}')
async def fill_piece(set_id: UUID, position: int, body: PieceFill, db: Rest = Depends(db_for)):
    """Fills a piece with one of my things by hand, or (item_id null) empties it. Owner-scoped writes under RLS: a
    thing that isn't mine, a set that isn't on my tab and a piece that isn't there are refused by the table's keys."""
    if position < 1 or position > MAX_PIECES:
        raise HTTPException(404, detail={'message': "That piece isn't there."})
    key = {'set_id': f'eq.{set_id}', 'position': f'eq.{position}', 'select': 'item_id'}
    if body.item_id is None:
        rows = await _db(db.delete('set_piece_items', key))
        return {'filled': False, 'cleared': bool(rows)}
    item = str(body.item_id)
    try:
        return await _fill(db, set_id, position, item, key)
    except HTTPException as e:
        if e.status_code == 404:
            raise HTTPException(404, detail={'message': "That piece or that thing isn't there any more."}) from None
        raise


async def _fill(db: Rest, set_id: UUID, position: int, item: str, key: dict) -> dict:
    for _ in range(2):   # a second tap racing the first: its insert meets the first's row, and then updates it
        if await _db(db.update('set_piece_items', key, {'item_id': item})):
            return {'filled': True}
        try:
            await _db(db.insert('set_piece_items', {'set_id': str(set_id), 'position': position, 'item_id': item}))
            return {'filled': True}
        except DbError as e:
            if not (isinstance(e.body, dict) and e.body.get('code') == '23505'):
                raise
    raise HTTPException(409, detail={'message': 'That piece was just filled; try again.'})


# ---- The item page's In sets (S15b) -----------------------------------------------------------------------------

MAX_ITEM_SETS = 20   # a thing in more sets than this shows the first 20 by name, and the page says how many more
CELLS_SELECT = 'position,name,work_id,works(title,release_works(releases(items(id))))'


def strip_cells(members: list[dict], fills: list[dict], item_id: str) -> list[dict]:
    """The set as a strip, one cell per piece in number order: `this` (this thing holds it, by its film or because I
    filled the piece with it), `owned` (another of my things holds it) or `gap`."""
    filled = {f['position']: f['item_id'] for f in fills}
    cells = []
    for m in sorted(members, key=lambda m: m['position']):
        # A piece filled by hand is held by that thing alone (the same rule as piece_things): its film's things don't count.
        holders = {filled[m['position']]} if m['position'] in filled else {i['id'] for i in _held_by(m)}
        state = 'gap' if not holders else 'this' if item_id in holders else 'owned'
        cells.append({'position': m['position'], 'name': m.get('name') or (m.get('works') or {}).get('title') or '',
                      'state': state})
    return cells


async def sets_that_count(db: Rest, candidates: list[str]) -> list[dict]:
    """Of the sets a thing belongs to, the ones that count on its page: the sets on MY Sets tab, with their progress.
    This is the one place that decides it for the item page: set_progress() answers only for sets on my tab. Only sets
    on my tab count, everywhere (Ethan, 2026-12-04); collection_summaries() counts a collection's Sets the same way."""
    if not candidates:
        return []
    return await db.rpc('set_progress', {'p_set_ids': candidates})


@router.get('/items/{item_id}/sets')
async def item_sets(item_id: UUID, db: Rest = Depends(db_for)):
    """The sets one of my things is in, for the item page's In sets: {sets: [{id, name, mine, total, have, need, done,
    cells: [{position, name, state: this | owned | gap}], hand: [positions this thing fills by hand]}], more: N}, by
    name. At most MAX_ITEM_SETS are shown (the first by name); `more` is how many were left out (0 for none). A thing
    is in a set through its release's films (the set's piece is that film) or because I filled a piece with it. Only
    sets on my Sets tab count (see sets_that_count). A thing that isn't mine or isn't there is 404."""
    item = await db.select('items', {'select': 'id,release_id', 'id': f'eq.{item_id}'})
    if not item:
        raise HTTPException(404, detail={'message': "That item isn't there any more."})
    candidates: list[str] = []
    if item[0]['release_id']:
        films = await db.select('release_works', {'select': 'works(set_members(set_id))',
                                                  'release_id': f"eq.{item[0]['release_id']}"})
        candidates += [m['set_id'] for f in films for m in (f.get('works') or {}).get('set_members') or []]
    hand = await db.select('set_piece_items', {'select': 'set_id', 'item_id': f'eq.{item_id}'})
    candidates += [h['set_id'] for h in hand]
    candidates = list(dict.fromkeys(candidates))
    found = sorted(await sets_that_count(db, candidates), key=lambda r: (r['name'].lower(), r['id']))
    rows = found[:MAX_ITEM_SETS]   # by name first, then cut: the same sets every time
    pieces = await asyncio.gather(*(db.select('set_members', {'select': CELLS_SELECT, 'set_id': f"eq.{r['id']}",
                                                              'order': 'position.asc'}) for r in rows))
    fills = await asyncio.gather(*(db.select('set_piece_items', {'select': 'position,item_id', 'set_id': f"eq.{r['id']}"})
                                   for r in rows))
    sets = [{**{k: r[k] for k in SET_FIELDS}, 'cells': strip_cells(m, f, str(item_id)),
             'hand': sorted(x['position'] for x in f if x['item_id'] == str(item_id))}
            for r, m, f in zip(rows, pieces, fills)]
    return {'sets': sets, 'more': len(found) - len(rows)}
