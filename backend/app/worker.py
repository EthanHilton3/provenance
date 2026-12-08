"""The intake worker. Run from backend/:  python -m app.worker   (or --once to drain the queue and exit)

Claims one job at a time with claim_intake_job() (FOR UPDATE SKIP LOCKED), so any number of worker processes can run
side by side. Per job: find the job's photos (a stack of up to 4 of one item, in order), re-check they belong to the
job's owner, download them with the service key, ask the model in one call (Luna for one item, Sol for a group photo),
validate and clip the answer, and write it back as the job's
`card` with status 'needs_review' (the owner confirms it in S10; 'done' means an item was saved).

What can go wrong, and what happens:
* The worker crashes mid-job: the job stays 'processing' with its lease time. After the lease, the next claim takes it
  again (attempts + 1). If that was the last attempt, fail_stale_intake_jobs() marks it failed instead.
* The model errors or its answer is unusable: back to 'queued' with run_after pushed out (exponential backoff) and the
  reason in `error`; after the last attempt, 'failed' with that reason.
* The job itself is wrong (no photo, a photo that isn't the owner's, a missing or unreadable file): 'failed' at once.
* A barcode read off the photos (P2, `barcode_source` 'photo'): looked up before the model, through the scan page's
  own lookup and budget (barcodes.find(): the shared catalog, the cache, then UPCitemdb within the app's and the
  owner's daily share), as the job's owner. A found or not-found answer is final; 'unavailable' is asked again on the
  next attempt, and at the per-minute cap the worker waits and asks again (75 s at most). The outcome and the release found are written with the
  job's result; a hit is offered on the card, never saved for the owner. A miss, a spent budget or a lookup that
  fails changes nothing: the model still reads the photos and the card is made as before. A scan miss
  (`barcode_source` 'scan_miss') was looked up already and is never looked up again.
* Two workers: the claim never hands one job to two workers. If a worker overruns its lease and another reclaims the
  job, the late worker's write matches nothing (every write is filtered by id, owner_id, locked_by = this worker and
  status = 'processing'), so a job's result is written once. The AI call's timeout is well under the lease.

The model's answer is data: schema-checked, clipped, and stored as `card`. It never chooses ids, owners or statuses, and
nothing in it is executed. Logs carry job ids, statuses, tokens and cost; never keys, tokens or photo contents.
"""
import argparse
import asyncio
import logging
import os
import socket
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone

import httpx

from . import gtin
from .ai import MAX_STACK, AIError, Categories, OpenAIClient, UnreadablePhoto, propose
from .config import get_settings
from .db import DbError, Rest, service_db
from .images import Unreadable, turned_jpeg
from .storage import Storage, StorageError, service_storage

logger = logging.getLogger('app.worker')

LEASE_SECONDS = 300      # claim_intake_job's default lease
BACKOFF_SECONDS = 30     # 30 s, then 60 s, ... between attempts
# A barcode lookup refused for the per-minute cap (app-wide: a batch of barcode photos meets it) waits and asks again,
# inside the lease, up to this long in all; then the card is made without it (the next attempt asks again).
LOOKUP_WAIT_SECONDS = 15
LOOKUP_WAIT_LIMIT = 75
FINAL_LOOKUPS = ('found', 'not_found')  # 'unavailable' is not final: a later attempt asks again
POLL_SECONDS = 2


# (barcode, the job owner's id) -> barcodes.find()'s answer: {'status': found | not_found | unavailable, 'release'...}
BarcodeLookup = Callable[[gtin.Barcode, str], Awaitable[dict]]


class JobProblem(Exception):
    """Something is wrong with the job itself; retrying will not help."""


def add_usage(total: dict | None, call: dict | None) -> dict | None:
    """Usage summed over every call for a job, failed ones included (they cost money too)."""
    if not call:
        return total
    out = dict(total or {})
    for k in ('input_tokens', 'cached_tokens', 'output_tokens', 'reasoning_tokens', 'latency_ms'):
        out[k] = out.get(k, 0) + call.get(k, 0)
    out['cost_usd'] = round(out.get('cost_usd', 0) + call.get('cost_usd', 0), 6)
    out['calls'] = out.get('calls', 0) + 1
    out['model'] = call['model']
    if 'prompt_version' in call:
        out['prompt_version'] = call['prompt_version']
    return out


async def load_categories(db: Rest) -> Categories:
    rows = await db.select('categories', {'select': 'id,name,parent_id,description,field_template',
                                          'owner_id': 'is.null'})
    return Categories.from_rows(rows)


class Worker:
    def __init__(self, db: Rest, storage: Storage, ai: OpenAIClient, categories: Categories, *, name: str | None = None,
                 lease_seconds: float = LEASE_SECONDS, backoff_seconds: float = BACKOFF_SECONDS,
                 barcodes: BarcodeLookup | None = None, lookup_wait_seconds: float = LOOKUP_WAIT_SECONDS):
        self.db, self.storage, self.ai, self.categories = db, storage, ai, categories
        self.barcodes = barcodes  # None: no lookups (the card still gets the code, as a scan miss does)
        self.lookup_wait_seconds = lookup_wait_seconds
        self.name = name or f'{socket.gethostname()}-{os.getpid()}-{uuid.uuid4().hex[:6]}'
        self.lease_seconds = lease_seconds
        self.backoff_seconds = backoff_seconds

    @property
    def _lease(self) -> str:
        return f'{self.lease_seconds} seconds'

    async def run_once(self) -> bool:
        """Claims and handles one job. False when there was nothing to claim."""
        reaped = await self.db.rpc('fail_stale_intake_jobs', {'p_lease': self._lease})
        if reaped:
            logger.warning('%s job(s) failed: their worker stopped on the last attempt', reaped)
        rows = await self.db.rpc('claim_intake_job', {'p_worker': self.name, 'p_lease': self._lease})
        if not rows:
            return False
        await self.handle(rows[0])
        return True

    async def run_forever(self, poll_seconds: float = POLL_SECONDS, stop_when_idle: bool = False) -> None:
        while True:
            try:
                busy = await self.run_once()
            except Exception:  # noqa: BLE001 - keep the worker alive; the job's lease brings it back
                logger.exception('worker %s: unexpected error; the claimed job (if any) retries after its lease', self.name)
                busy = False
            if busy:
                continue
            if stop_when_idle:
                return
            await asyncio.sleep(poll_seconds)

    async def handle(self, job: dict) -> None:
        jid = job['id']
        usage = job.get('usage')
        logger.info('job %s: claimed (%s, attempt %s/%s)', jid, job['mode'], job['attempts'], job['max_attempts'])
        found: dict = {}  # the barcode lookup's columns, written with whatever this attempt ends in
        try:
            photos = await self._photos(job)
            found = await self._lookup(job)
            jpegs = [await self._read(p) for p in photos]
            card, call = await propose(self.ai, job['mode'], jpegs, self.categories)
        except (JobProblem, UnreadablePhoto) as e:
            await self._write(job, {'status': 'failed', 'error': str(e), 'usage': usage, **found})
            return
        except AIError as e:
            await self._retry_or_fail(job, e.reason, add_usage(usage, e.usage), found)
            return
        except StorageError as e:  # before DbError: it is a subclass
            if e.status in (400, 404):  # Storage answers a missing object with either
                await self._write(job, {'status': 'failed', 'error': 'The photo file is missing', 'usage': usage, **found})
            else:
                await self._retry_or_fail(job, f'Could not read the photo from storage (HTTP {e.status})', usage, found)
            return
        except DbError as e:
            await self._retry_or_fail(job, f'Could not read the job from the database (HTTP {e.status})', usage, found)
            return
        usage = add_usage(usage, call)
        logger.info('job %s: %s %s in (%s cached), %s out, $%.6f, %s ms', jid, call['model'], call['input_tokens'],
                    call['cached_tokens'], call['output_tokens'], call['cost_usd'], call['latency_ms'])
        await self._write(job, {'status': 'needs_review', 'card': card, 'error': None, 'usage': usage, **found})

    async def _lookup(self, job: dict) -> dict:
        """P2: a barcode read off the photos, looked up before the model, as the job's owner. Returns the columns to
        write ({} when there is nothing to look up). Only a code read off a photo and only in single mode: a scan miss
        was looked up on the scan page already. 'found' and 'not_found' are final (a retry after a model error never
        spends a second lookup); 'unavailable' (a spent budget, a cool-down, a catalog error) is not, so a later
        attempt asks again. Refused for the per-minute cap, it waits and asks again within LOOKUP_WAIT_LIMIT. Never
        raises: the card is made from the photos either way."""
        if (self.barcodes is None or not job.get('barcode') or job.get('barcode_source') != 'photo'
                or job.get('mode') != 'single' or job.get('barcode_lookup') in FINAL_LOOKUPS):
            return {}
        waited = 0.0
        while True:
            try:
                answer = await self.barcodes(gtin.parse(job['barcode']), job['owner_id'])
            except Exception as e:  # noqa: BLE001 - the lookup is a bonus; the photos still get read
                logger.warning('job %s: barcode lookup failed (%s); the card is made from the photos', job['id'],
                               type(e).__name__)
                return {'barcode_lookup': 'unavailable'}
            status = answer.get('status')
            release = answer.get('release') or {}
            if status == 'found' and release.get('id'):
                logger.info('job %s: barcode found in %s', job['id'], answer.get('source'))
                return {'barcode_lookup': 'found', 'barcode_release_id': release['id']}
            if status == 'not_found':
                logger.info('job %s: barcode not found (%s)', job['id'], answer.get('source'))
                return {'barcode_lookup': 'not_found'}
            if answer.get('reason') == 'minute' and waited + self.lookup_wait_seconds <= LOOKUP_WAIT_LIMIT:
                logger.info('job %s: barcode lookups at the per-minute cap; asking again in %.0f s', job['id'],
                            self.lookup_wait_seconds)
                await asyncio.sleep(self.lookup_wait_seconds)
                waited += self.lookup_wait_seconds
                continue
            logger.info('job %s: barcode lookup unavailable (%s)', job['id'], answer.get('reason'))
            return {'barcode_lookup': 'unavailable'}

    async def _read(self, photo: dict) -> bytes:
        """A photo's file, turned as its owner turned it (U3, photos.turn): the file is never rewritten, so the turn is
        applied here, in memory, before the AI reads it."""
        data = await self.storage.download(photo['storage_path'])
        try:
            return await asyncio.to_thread(turned_jpeg, data, photo.get('turn') or 0)
        except (Unreadable, ValueError):
            raise UnreadablePhoto('The photo file could not be read') from None

    async def _photos(self, job: dict) -> list[dict]:
        """The job's photos in order (position, then upload time; the first is the main one), re-checked against the
        job's owner (the database's composite key already ties them; this holds even if that ever changes). Not filtered
        by owner in the query, so a mismatch is seen, not hidden. A single-mode job sends as many as its photo_count
        (what create_intake_jobs() counted toward the daily limit), at most MAX_STACK; a group photo is one photo. A
        photo linked to the job afterwards (an owner can set photos.intake_job_id through the API) is never sent, so it
        cannot spend past the limit."""
        rows = await self.db.select('photos', {'select': 'id,owner_id,storage_path,turn', 'intake_job_id': f'eq.{job["id"]}',
                                               'order': 'position.asc,created_at.asc'})
        if not rows:
            raise JobProblem('The photo for this job was deleted')
        owner = job['owner_id']
        for r in rows:
            if r['owner_id'] != owner or not r['storage_path'].startswith(f'{owner}/'):
                logger.warning('job %s: photo %s does not belong to the job owner; job failed', job['id'], r['id'])
                raise JobProblem("This job's photo does not belong to its owner")
        if job['mode'] != 'single':
            return rows[:1]
        return rows[:max(1, min(job.get('photo_count') or 1, MAX_STACK))]

    async def _retry_or_fail(self, job: dict, reason: str, usage: dict | None, found: dict | None = None) -> None:
        if job['attempts'] >= job['max_attempts']:
            await self._write(job, {'status': 'failed', 'usage': usage, **(found or {}),
                                    'error': f'{reason}. Gave up after {job["attempts"]} tries.'})
            return
        delay = self.backoff_seconds * 2 ** (job['attempts'] - 1)
        run_after = datetime.now(timezone.utc) + timedelta(seconds=delay)
        await self._write(job, {'status': 'queued', 'run_after': run_after.isoformat(), 'usage': usage, **(found or {}),
                                'error': f'{reason}; will retry'})

    async def _write(self, job: dict, values: dict) -> bool:
        """Scoped to this job, its owner and this worker's live claim. False if the claim was lost (nothing written)."""
        rows = await self.db.update(
            'intake_jobs',
            {'id': f'eq.{job["id"]}', 'owner_id': f'eq.{job["owner_id"]}', 'locked_by': f'eq.{self.name}',
             'status': 'eq.processing', 'select': 'id'},
            {**values, 'locked_by': None, 'locked_at': None},
        )
        if not rows:
            logger.warning('job %s: claim lost to another worker; this result was dropped', job['id'])
            return False
        logger.info('job %s: %s%s', job['id'], values['status'], f' ({values["error"]})' if values.get('error') else '')
        return True


def barcode_lookup(http: httpx.AsyncClient, db: Rest, *, fake: bool = False) -> BarcodeLookup:
    """The scan page's lookup for the worker (P2). With --fake, UPCitemdb is asked only when UPCITEMDB_URL points at a
    local stand-in (app/fake_upc.py): the fake worker never spends the real catalog's daily lookups. The shared
    catalog and the cache answer either way."""
    from .barcodes import find
    url = get_settings().upcitemdb_url
    provider = not fake or url.startswith(('http://127.0.0.1', 'http://localhost'))

    async def lookup(bc: gtin.Barcode, owner_id: str) -> dict:
        return await find(db, db, http, bc, owner_id, provider=provider)
    return lookup


async def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog='python -m app.worker', description='Provenance intake worker')
    ap.add_argument('--once', action='store_true', help='drain the queue, then exit')
    ap.add_argument('--poll', type=float, default=POLL_SECONDS, help='seconds between checks when the queue is empty')
    ap.add_argument('--fake', action='store_true',
                    help='canned answers instead of OpenAI (app/fake_ai.py); local Supabase only, no cost')
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    logging.getLogger('httpx').setLevel(logging.WARNING)  # its INFO lines are one per request

    settings = get_settings()
    if args.fake:
        # The worker claims ANY queued job, so canned answers must never reach a real queue.
        if not settings.supabase_url.startswith(('http://127.0.0.1', 'http://localhost')):
            raise SystemExit('--fake runs against local Supabase only')
    elif not settings.openai_api_key.get_secret_value():
        raise SystemExit('OPENAI_API_KEY is not set')
    async with httpx.AsyncClient(timeout=30) as http:
        db = service_db(http)
        if args.fake:
            from .fake_ai import FakeAIClient
            ai = FakeAIClient()
        else:
            ai = OpenAIClient(http, settings.openai_api_key.get_secret_value())
        worker = Worker(db, service_storage(http), ai, await load_categories(db),
                        barcodes=barcode_lookup(http, db, fake=args.fake))
        logger.info('worker %s started%s: %s categories, lease %ss', worker.name, ' with the FAKE model' if args.fake else '',
                    len(worker.categories.ids), worker.lease_seconds)
        await worker.run_forever(poll_seconds=args.poll, stop_when_idle=args.once)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass  # a job in flight goes back to the queue after its lease
