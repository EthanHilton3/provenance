"""User-created shared releases and work links (S12).

POST /api/releases: when the owner confirms a card and chooses to share it, this makes the shared release (and its
work) from the catalog facts they approved, before the item is saved with its release_id. What is shared is fixed by
the request model, which accepts nothing else: the release's title, format and edition, the barcode if there is one,
the work (a catalog entry, or "none of these": title, year and kind), and its full price (R1: MSRP, kept if the
release already has one). Notes, photos, occasions, people, price,
location and condition stay on the private item. The shared rows record who created them (created_by), which only the
backend can read.

Duplicates: with a barcode, the unique index decides (an existing release is returned unchanged). Without one, the
release's canonical text is embedded (app/embeddings.py) and create_user_release() looks for a near-identical release
under a lock; if it finds one it creates nothing and returns status 'similar', and the card asks "this looks like an
existing release; use it?". "No, mine is different" sends the same request again with that release in `declined`.
Nothing is ever merged automatically. If the check cannot run (OpenAI down, a cap reached), status 'unavailable': the
card saves the item without a shared release rather than risk a duplicate.

A new work ("none of these", or a game) takes the search title cleaned of console, format, edition and set words
(catalog.work_title()), here so every client gets it; nothing left means no work. A film title that names a box set
(catalog.set_without_work(), as the search decides) makes no work either (F7): the release is shared on its own, or
with the box's films. A show's "complete series" still makes the show's work, even when sent as a film.
POST /api/releases/work-title says what that title will be, for the card to show before saving.

A box set (F5) is one release with several works, in order (release_works): the work is a TMDB collection's ref
(all its films that are out) or `refs`, the films the owner kept ticked on the card. Each film is made a shared work
from the catalog's facts, then the release and all its links are made in one transaction under the S12 lock.

A catalog work is never written from what the client sends: the API reads the entry's facts itself (Catalog.work()),
so a user cannot attach a made-up title to a TMDB id. Users still cannot write works or releases; this goes through
service-role database functions, and an existing shared release or work is never changed by another user.
"""
import logging
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import gtin
from .auth import AuthUser, current_user, db_for
from .catalog import FILM_REF_RE, REF_RE, Catalog, Unavailable, set_without_work, work_title
from .config import Settings, get_settings
from .db import Rest, service_db
from .embeddings import EmbeddingError, FakeEmbeddings, OpenAIEmbeddings, canonical_text, embed_release_text, norm_format
from .items import FullPrice

logger = logging.getLogger(__name__)
router = APIRouter()

RELEASE_FIELDS = ('id', 'barcode', 'title', 'edition', 'format', 'publisher', 'release_year', 'verified', 'msrp',
                  'msrp_currency')   # R1: the full price, a catalog fact like the rest
WORK_FIELDS = ('id', 'title', 'year', 'kind', 'catalog_ref')
SIMILAR_FIELDS = ('id', 'barcode', 'title', 'edition', 'format', 'release_year', 'work_title', 'work_year', 'work_titles')


WorkKind = Literal['movie', 'tv', 'book', 'game', 'other']


class NewWork(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=300)
    year: int | None = Field(default=None, ge=1000, le=3000)
    kind: WorkKind = 'other'


class WorkTitle(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=300)
    kind: WorkKind = 'other'


MAX_SET = 50   # works on one release (the database's limit too)


def check_refs(ref: str | None, refs: list[str] | None) -> None:
    if ref is not None and not REF_RE.match(ref):
        raise ValueError('Not a catalog reference')
    if refs is not None:
        if any(not FILM_REF_RE.match(r) for r in refs):
            raise ValueError('A set lists films, shows or books by their catalog references')
        if len(set(refs)) != len(refs):
            raise ValueError('A set lists each work once')


class WorkPick(BaseModel):
    """A catalog candidate's ref (a TMDB collection's means all its films), the films of a set (`refs`, in order),
    or a new work ("none of these")."""
    model_config = ConfigDict(extra='forbid')
    ref: str | None = Field(default=None, max_length=60)
    refs: list[str] | None = Field(default=None, min_length=2, max_length=MAX_SET)
    new: NewWork | None = None

    @model_validator(mode='after')
    def _one(self):
        if sum(x is not None for x in (self.ref, self.refs, self.new)) != 1:
            raise ValueError('Send a catalog ref, the refs of a set, or a new work')
        check_refs(self.ref, self.refs)
        return self


class ReleaseCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=300)
    format: str | None = Field(default=None, max_length=100)
    edition: str | None = Field(default=None, max_length=100)
    barcode: str | None = Field(default=None, max_length=40)
    work: WorkPick | None = None
    declined: list[UUID] = Field(default_factory=list, max_length=20)
    full_price: FullPrice | None = None   # R1: a new release starts with it; an existing one keeps its own

    @model_validator(mode='after')
    def _barcode(self):
        if self.barcode:
            try:
                self.barcode = gtin.parse(self.barcode).code
            except gtin.BadBarcode as e:
                raise ValueError(str(e)) from None
        else:
            self.barcode = None
        return self


class WorkLink(BaseModel):
    """One catalog ref (a collection's means all its films), or the films of a set."""
    model_config = ConfigDict(extra='forbid')
    ref: str | None = Field(default=None, max_length=60)
    refs: list[str] | None = Field(default=None, min_length=2, max_length=MAX_SET)

    @model_validator(mode='after')
    def _one(self):
        if (self.ref is None) == (self.refs is None):
            raise ValueError('Send a catalog ref or the refs of a set')
        check_refs(self.ref, self.refs)
        return self


def pick(row: dict | None, fields) -> dict | None:
    return {k: row.get(k) for k in fields} if row else None


def vector_text(v: list[float]) -> str:
    return '[' + ','.join(f'{x:.7g}' for x in v) + ']'


def embeddings_client(settings: Settings, http):
    if settings.embeddings_fake:
        if not settings.supabase_is_local:
            raise RuntimeError('EMBEDDINGS_FAKE is for local Supabase only')
        return FakeEmbeddings()
    key = settings.openai_api_key.get_secret_value()
    return OpenAIEmbeddings(http, key) if key else None


async def catalog_fact(catalog: Catalog, ref: str) -> dict:
    """The catalog's facts for a ref. HTTPException if they can't be had."""
    try:
        return await catalog.work(ref)
    except Unavailable as e:
        raise HTTPException(503, detail={'message': f'{e}; try again, or save without linking'}) from None
    except LookupError as e:
        raise HTTPException(422, detail={'message': str(e)}) from None


async def work_of_fact(svc: Rest, fact: dict, user: AuthUser) -> dict:
    source, ident = fact['ref'].split(':', 1)
    return await svc.rpc('work_from_catalog', {
        'p_ref': fact['ref'], 'p_title': fact['title'], 'p_year': fact.get('year'), 'p_kind': fact['kind'],
        'p_external_ids': {source: int(ident) if ident.isdigit() else ident}, 'p_created_by': user.id,
    })


async def catalog_works(svc: Rest, catalog: Catalog, refs: list[str], user: AuthUser) -> list[dict]:
    """The shared works for catalog refs, in order; a collection's ref gives each of its films. Every fact comes from
    the catalog (a collection's search stored its films' facts), never from the client."""
    facts = []
    for ref in refs:
        fact = await catalog_fact(catalog, ref)
        if fact.get('kind') == 'collection':
            if not fact.get('parts'):
                raise HTTPException(422, detail={'message': 'That set has no films in the catalog yet'})
            facts += fact['parts']
        else:
            facts.append(fact)
    return await works_of_facts(svc, facts, user)


async def works_of_facts(svc: Rest, facts: list[dict], user: AuthUser) -> list[dict]:
    """The shared works for catalog facts, in order, each once: found or made by its own catalog ref (a TMDB film by
    its tmdb_movie id), never by its title. A box set's films (F5) and a TMDB collection's catalog set (S15a) both
    come through here, so a film is one work however it was first met."""
    seen, out = set(), []
    for fact in facts:
        if fact['ref'] in seen:
            continue
        seen.add(fact['ref'])
        out.append(await work_of_fact(svc, fact, user))
    if len(out) > MAX_SET:
        raise HTTPException(422, detail={'message': f'A set links at most {MAX_SET} works'})
    return out


@router.post('/releases')
async def create_release(body: ReleaseCreate, request: Request, user: AuthUser = Depends(current_user)):
    """status: created (a new shared release), existing (its barcode already had one: that one, unchanged), similar
    (nothing created; `similar` lists near-identical releases to offer), unavailable (the duplicate check can't run;
    save the item without a shared release)."""
    http, settings = request.app.state.http, get_settings()
    svc = service_db(http)
    works, new_work, year = [], None, None
    if body.work and (body.work.ref or body.work.refs):
        works = await catalog_works(svc, Catalog(svc, http, settings, user.id), body.work.refs or [body.work.ref], user)
        year = works[0].get('year') if len(works) == 1 else None   # a set has no one year
    elif body.work and body.work.new:
        year = body.work.new.year
        # F7: "None of these" on a box of films shares no work: its cleaned title ("The Lord of the Rings") would be
        # a film nobody made. The release is still made, with no work, and can be given its films later.
        new = body.work.new
        title = '' if set_without_work(new.title, new.kind) else work_title(new.title, new.kind)
        if title:   # nothing but copy words (or a set's name): the release gets no work
            new_work = {**body.work.new.model_dump(), 'title': title}
    fmt = norm_format(body.format) or None

    vector = None
    client = embeddings_client(settings, http)
    try:
        if client is None:
            raise EmbeddingError('The duplicate check is not set up')
        vector = await embed_release_text(svc, client, canonical_text(body.title, fmt, body.edition, year), user.id,
                                          per_user=settings.embed_per_user_daily, per_minute=settings.embed_per_minute,
                                          daily=settings.embed_daily_budget)
    except EmbeddingError as e:
        if not body.barcode:   # without the check a twin could be made; with a barcode the unique index guards
            logger.warning('duplicate check unavailable: %s', e.reason)
            return {'status': 'unavailable', 'release': None, 'similar': [], **works_out(works),
                    'message': f"{e.reason}. Your item can still be saved, without a shared release."}

    out = await svc.rpc('create_user_release', {
        'p_title': body.title, 'p_format': fmt, 'p_edition': body.edition, 'p_barcode': body.barcode,
        'p_embedding': vector_text(vector) if vector else None,
        'p_work_id': works[0]['id'] if len(works) == 1 else None, 'p_new_work': new_work,
        'p_created_by': user.id, 'p_max_distance': settings.duplicate_max_distance,
        'p_declined': [str(d) for d in body.declined],
        'p_work_ids': [w['id'] for w in works] if len(works) > 1 else None,
        'p_msrp': str(body.full_price.amount) if body.full_price else None,
        'p_msrp_currency': body.full_price.currency if body.full_price else 'USD',
    })
    return {'status': out['status'], 'release': pick(out.get('release'), RELEASE_FIELDS), **works_out(works),
            'similar': [{**pick(s, SIMILAR_FIELDS), 'distance': round(s['distance'], 4)} for s in out.get('similar') or []],
            'message': None}


def works_out(works: list[dict]) -> dict:
    """`work`: the first (or only) work, as before F5; `works`: all of them, in order (a box set's films)."""
    return {'work': pick(works[0], WORK_FIELDS) if works else None, 'works': [pick(w, WORK_FIELDS) for w in works]}


@router.post('/releases/work-title')
async def preview_work_title(body: WorkTitle, user: AuthUser = Depends(current_user)):
    """The title a new shared work would take: {title}, null when no work would be made (nothing but copy words, or
    a box set's name). Reads and writes nothing."""
    return {'title': None if set_without_work(body.title, body.kind) else work_title(body.title, body.kind) or None}


@router.get('/releases/{release_id}')
async def get_release(release_id: UUID, db: Rest = Depends(db_for)):
    """A shared release and its works in order (a box set lists every film), read as the user: catalog columns only."""
    rows = await db.select('releases', {'select': f'{",".join(RELEASE_FIELDS)},release_works(position,works({",".join(WORK_FIELDS)}))',
                                        'id': f'eq.{release_id}'})
    if not rows:
        raise HTTPException(404, 'No such release')
    rel = rows[0]
    return {**pick(rel, RELEASE_FIELDS), 'works': ordered_works(rel.get('release_works'))}


def ordered_works(links: list[dict] | None) -> list[dict]:
    """release_works rows (with their works embedded) -> the works in the release's order."""
    links = sorted(links or [], key=lambda rw: (rw.get('position') is None, rw.get('position') or 0))
    return [pick(rw['works'], WORK_FIELDS) for rw in links if rw.get('works')]


@router.post('/releases/{release_id}/work')
async def link_work(release_id: UUID, body: WorkLink, request: Request, user: AuthUser = Depends(current_user)):
    """Gives a release that has no work yet (a barcode release) the catalog work the owner picked, or a set's films.
    A release that already has works keeps them: `linked` is false and `work`/`works` are the ones it has."""
    http, settings = request.app.state.http, get_settings()
    svc = service_db(http)
    works = await catalog_works(svc, Catalog(svc, http, settings, user.id), body.refs or [body.ref], user)
    if len(works) == 1:
        out = await svc.rpc('link_release_work', {'p_release_id': str(release_id), 'p_work_id': works[0]['id']})
        ids = [out['work_id']]
    else:
        out = await svc.rpc('link_release_works', {'p_release_id': str(release_id), 'p_work_ids': [w['id'] for w in works]})
        ids = out['work_ids']
    if not out['linked']:   # every work it already had (one, or a whole set), in its order
        rows = await svc.select('release_works', {'select': f'position,works({",".join(WORK_FIELDS)})',
                                                  'release_id': f'eq.{release_id}'})
        works = ordered_works(rows) or [row for wid in ids for row in await svc.select(
            'works', {'select': ','.join(WORK_FIELDS), 'id': f'eq.{wid}'})]
    return {'linked': out['linked'], **works_out(works)}
