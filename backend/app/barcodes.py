"""Barcode lookup: a barcode -> the shared release, with no AI call.

Order, cheapest first:
1. `releases` by barcode, on its unique index, as the user (every signed-in user may read releases). No outside call.
2. `catalog_cache` (backend only): a cached hit or a cached miss, until it expires.
3. UPCitemdb, if the shared daily budget allows (begin_catalog_call() in the database). Hits are cached for 30 days
   and misses for 7 (the catalog may add the product later). A 429, a timeout or a server error is never cached, so
   the next scan asks again; a 429 also pauses every lookup for as long as it asks.

A hit becomes a shared release through release_from_catalog() (INSERT ... ON CONFLICT DO NOTHING, as the service
role): two people scanning the same new barcode at once get one release, and an existing release is never changed.
Users cannot write releases themselves. Edition and format are left empty on the release: the catalog rarely states
them reliably, so they are hints for the card (upc.hints()), and what the owner answers is saved on their item.

Every code passes gtin.parse() (check digit, canonical form) before any of this.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from . import gtin
from .auth import AuthUser, current_user, db_for
from .config import get_settings
from .db import DbError, Rest, service_db
from .upc import UpcItemDb, UpcResult, hints

logger = logging.getLogger(__name__)
router = APIRouter()

PROVIDER = 'upcitemdb'
HIT_TTL = timedelta(days=30)
MISS_TTL = timedelta(days=7)
# R1: msrp and msrp_currency, the release's full price (a catalog fact; null until someone gives it one).
RELEASE_COLUMNS = 'id,barcode,title,edition,format,publisher,release_year,verified,attributes,msrp,msrp_currency'
# S12: the release's work, if it has one, so the card shows it instead of searching the catalog.
RELEASE_SELECT = RELEASE_COLUMNS + ',release_works(position,works(id,title,year,kind,catalog_ref))'

Status = Literal['found', 'not_found', 'unavailable']
Source = Literal['releases', 'cache', 'upcitemdb'] | None


class Lookup(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: str = Field(max_length=40)


def _public_release(r: dict) -> dict:
    """`work`: the release's first work (S12); `works`: all of them in order, so a box set shows every film (F5)."""
    links = sorted(r.get('release_works') or [], key=lambda rw: (rw.get('position') is None, rw.get('position') or 0))
    works = [rw['works'] for rw in links if rw.get('works')]
    return {**{k: r.get(k) for k in RELEASE_COLUMNS.split(',')}, 'work': works[0] if works else None, 'works': works}


def _product_of(release: dict) -> dict:
    """The catalog fields a release keeps, in the shape hints() reads."""
    cat = (release.get('attributes') or {}).get('catalog') or {}
    return {'title': release.get('title'), 'brand': release.get('publisher'), 'category': cat.get('category'),
            'model': cat.get('model')}


def _answer(bc: gtin.Barcode, status: Status, source: Source, release: dict | None = None, *,
            message: str | None = None, reason: str | None = None) -> dict:
    return {'barcode': bc.code, 'barcode_kind': bc.kind, 'status': status, 'source': source,
            'release': _public_release(release) if release else None,
            'hints': hints(_product_of(release), bc.kind) if release else None,
            'message': message, 'reason': reason}


async def _release(svc: Rest, bc: gtin.Barcode, product: dict, user_id: str) -> dict:
    attrs = {'catalog': {'source': PROVIDER, 'category': product.get('category'), 'model': product.get('model')}}
    return await svc.rpc('release_from_catalog', {
        'p_barcode': bc.code, 'p_title': product['title'], 'p_publisher': product.get('brand'),
        'p_attributes': attrs, 'p_created_by': user_id,
    })


async def _cache(svc: Rest, key: str, value: dict, ttl: timedelta) -> None:
    now = datetime.now(timezone.utc)
    try:
        await svc.upsert('catalog_cache', {'key': key, 'response': value, 'fetched_at': now.isoformat(),
                                           'expires_at': (now + ttl).isoformat()}, on_conflict='key')
    except DbError as e:  # the lookup still worked; the next scan just asks again
        logger.error('Could not cache %s: %s', key, e)


async def _finish(svc: Rest, call_id: int, result: UpcResult) -> None:
    values = {'http_status': result.http_status, 'outcome': result.outcome, 'retry_after': None}
    if result.outcome == 'rate_limited':
        values['retry_after'] = (datetime.now(timezone.utc) + timedelta(seconds=result.retry_after or 60)).isoformat()
        logger.warning('UPCitemdb rate limited us for %.0f s (%s)', result.retry_after or 60, result.headers)
    elif result.outcome == 'error':
        logger.warning('UPCitemdb lookup failed: %s', result.reason)
    try:
        await svc.update('catalog_calls', {'id': f'eq.{call_id}'}, values)
    except DbError as e:
        logger.error('Could not record catalog call %s: %s', call_id, e)


async def find(reader: Rest, svc: Rest, http, bc: gtin.Barcode, user_id: str, *, provider: bool = True) -> dict:
    """The lookup itself, cheapest first (module docstring), for the scan page and the intake worker (P2) alike.
    `reader` reads releases: the user's own connection on the scan page, the service role in the worker (every
    signed-in user may read releases, so both see the same rows). `user_id` is whose daily share a provider call
    spends and who made a new release. `provider=False` stops before UPCitemdb (the fake worker against a real
    catalog URL): the shared catalog and the cache still answer, and anything else is 'unavailable'."""
    rows = await reader.select('releases', {'select': RELEASE_SELECT, 'barcode': f'eq.{bc.code}'})
    if rows:
        return _answer(bc, 'found', 'releases', rows[0])

    key = f'upc:{bc.code}'
    cached = await svc.select('catalog_cache', {'select': 'response', 'key': f'eq.{key}',
                                                'expires_at': f'gt.{datetime.now(timezone.utc).isoformat()}'})
    if cached:
        value = cached[0]['response'] or {}
        if value.get('found') and value.get('product', {}).get('title'):
            return _answer(bc, 'found', 'cache', await _release(svc, bc, value['product'], user_id))
        return _answer(bc, 'not_found', 'cache')

    if not provider:
        return _answer(bc, 'unavailable', None, reason='no_provider',
                       message='The barcode catalog is not asked from here')

    settings = get_settings()
    try:
        call_id = await svc.rpc('begin_catalog_call', {
            'p_provider': PROVIDER, 'p_user': user_id, 'p_daily': settings.upc_daily_budget,
            'p_per_user': settings.upc_per_user_daily, 'p_per_minute': settings.upc_per_minute,
        })
    except DbError as e:
        info = e.body if isinstance(e.body, dict) else {}
        if info.get('code') in ('PT429', 'PT503'):
            return _answer(bc, 'unavailable', None, message=info.get('message'), reason=info.get('details'))
        raise

    result = await UpcItemDb(http, settings.upcitemdb_url).lookup(bc)
    await _finish(svc, call_id, result)
    if result.outcome == 'hit':
        await _cache(svc, key, {'source': PROVIDER, 'found': True, 'product': result.product}, HIT_TTL)
        return _answer(bc, 'found', 'upcitemdb', await _release(svc, bc, result.product, user_id))
    if result.outcome == 'miss':
        await _cache(svc, key, {'source': PROVIDER, 'found': False}, MISS_TTL)
        return _answer(bc, 'not_found', 'upcitemdb')
    if result.outcome == 'rate_limited':
        return _answer(bc, 'unavailable', None, reason='rate_limited',
                       message='The barcode catalog is busy; try again in a little while')
    return _answer(bc, 'unavailable', None, reason='catalog_error',
                   message="The barcode catalog didn't answer; try again in a little while")


@router.post('/barcodes/lookup')
async def lookup(body: Lookup, request: Request, user: AuthUser = Depends(current_user), db: Rest = Depends(db_for)):
    """`status`: found (with the release and card hints), not_found (offer the photo or add by hand), or unavailable
    (budget spent, rate limited, catalog down: the same two choices, and scanning again later may find it).
    422 if the code is not a valid barcode."""
    try:
        bc = gtin.parse(body.code)
    except gtin.BadBarcode as e:
        raise HTTPException(422, detail={'message': str(e), 'reason': 'bad_barcode'}) from None
    http = request.app.state.http
    return await find(db, service_db(http), http, bc, user.id)


async def paused_until(svc: Rest) -> str | None:
    """When barcode lookups are refused for everyone (a cool-down after a 429, or the app's daily budget spent), the
    time they start again, ISO; else None. Only that time leaves here: nothing about who made the calls."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    try:
        rows = await svc.select('catalog_calls', {'select': 'called_at,retry_after', 'provider': f'eq.{PROVIDER}',
                                                  'called_at': f'gt.{(now - timedelta(days=1)).isoformat()}',
                                                  'order': 'called_at.asc'})
    except DbError as e:
        logger.warning('Could not read the barcode budget: %s', e)
        return None
    until = None
    cool = [datetime.fromisoformat(r['retry_after']) for r in rows if r.get('retry_after')]
    if cool and max(cool) > now:
        until = max(cool)
    if len(rows) >= settings.upc_daily_budget:
        # The oldest counted call leaves the 24-hour window, and with it one lookup comes back.
        day = datetime.fromisoformat(rows[len(rows) - settings.upc_daily_budget]['called_at']) + timedelta(days=1)
        until = max(until, day) if until else day
    return until.isoformat() if until else None


@router.get('/limits/today')
async def limits_today(request: Request, db: Rest = Depends(db_for)):
    """The caller's own daily counters for the Add buttons (P2): photos read by the AI today against the daily limit,
    and barcode lookups today against the per-user share, counted the way the budget counts them (a code the shared
    catalog or the cache answered is free). `next_at`: when the oldest counted one leaves the 24-hour window, so one
    at the limit can say when it frees up; null when none counts. `barcode_lookups.paused_until`: when lookups start
    again for everyone, while the app's budget is spent or the catalog asked us to wait (else null)."""
    rows = await db.rpc('intake_limits_today', {})
    row = (rows or [{}])[0] if isinstance(rows, list) else rows
    return {
        'photos': {'used': row.get('photos_used') or 0, 'limit': row.get('photos_limit') or 200,
                   'next_at': row.get('photos_next_at')},
        'barcode_lookups': {'used': row.get('lookups_used') or 0, 'limit': get_settings().upc_per_user_daily,
                            'next_at': row.get('lookups_next_at'),
                            'paused_until': await paused_until(service_db(request.app.state.http))},
    }
