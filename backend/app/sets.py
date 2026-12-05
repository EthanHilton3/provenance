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
import logging
import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import AuthUser, current_user, db_for, storage_for
from .catalog import Catalog, Unavailable
from .collections import _sign
from .config import get_settings
from .db import DbError, Rest, service_db, user_db
from .releases import catalog_fact, work_of_fact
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


def _set(row: dict, urls: dict) -> dict:
    return {**{k: row[k] for k in SET_FIELDS},
            'mosaic': [{'item_id': i, 'name': n, 'url': urls.get(p) if p else None}
                       for i, n, p in zip(row['mosaic_item_ids'], row['mosaic_names'], row['mosaic_paths'])]}


@router.get('/sets')
async def list_sets(db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The sets on my tab, newest on it first, each with its progress and a signed mosaic (never storage paths)."""
    rows = await db.rpc('set_progress', {'p_set_ids': None})
    urls = await _sign(storage, [p for r in rows for p in r['mosaic_paths']])
    return [_set(r, urls) for r in rows]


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
            works = [await work_of_fact(svc, part, user) for part in parts]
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
