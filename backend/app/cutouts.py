"""The cutout worker (V4a; docs/VISUAL_DIRECTION.md section 6.4). Run from backend/:

    python -m app.cutouts           # the real model, until stopped (Ctrl+C)
    python -m app.cutouts --once    # cut out everything waiting, then exit
    python -m app.cutouts --fake    # no model: a simple stand-in cutout, local Supabase only, for clicking through

It takes the background off photos whose owner asked for it (photos.cutout_wanted), one photo at a time, the main photo
first, with the free local BiRefNet model (`birefnet-general` through rembg, MIT). No OpenAI, no per-photo cost: it
never imports the AI client. rembg is an optional install (backend/requirements-cutouts.txt), imported only when the
real model runs, so the API and the tests never need it.

Per photo: claim it with claim_cutout() (FOR UPDATE SKIP LOCKED, a lease), check the row and its file belong to the
photo's owner, download the original with the service key, cut it out, trim it to the object (the alpha's bounding box
and a small margin), save it as WebP with transparency (at most CUTOUT_EDGE px on the long side) beside the original in
the private bucket, under a new name each time, then write the photo's cutout status and path. Nothing else: never a
fact about the item.

The cutout is made from the file as stored, never turned: the app shows it turned by the photo's turn (photos.turn),
exactly as it shows the original, so turning a photo never needs a new cutout.

What can go wrong, and what happens:
* The model errors, or storage can't be reached: back to 'queued' with cutout_run_after pushed out (30 s, then 60 s...)
  and the reason; after the last of 3 tries, 'failed' with it. The item page offers Try again.
* The photo is wrong (not the owner's, a missing or unreadable file, nothing found to cut out): 'failed' at once.
* The worker stops mid-photo: the photo stays 'working'; after the lease the next claim takes it again, or
  fail_stale_cutouts() marks it failed if that was the last try.
* The photo is deleted mid-run, or another worker took it over after this one's lease ran out: every write is filtered
  by id, owner_id, cutout_locked_by = this worker and cutout_status = 'working', so the late write matches nothing, and
  the file this worker uploaded is removed again. The cutout's name is new each time, so two workers never write the
  same file.
Logs carry photo ids, statuses and timings; never keys or file contents.
"""
import argparse
import asyncio
import io
import logging
import os
import socket
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

import httpx
from PIL import Image, ImageChops, ImageDraw, ImageFilter, UnidentifiedImageError

from .config import get_settings
from .db import DbError, Rest, service_db
from .storage import Storage, StorageError, service_storage

logger = logging.getLogger('app.cutouts')

LEASE_SECONDS = 300      # BiRefNet takes about 42 s a photo on a laptop CPU; a lease well over that
BACKOFF_SECONDS = 30     # 30 s, then 60 s, ... between tries
POLL_SECONDS = 2
MODEL = 'birefnet-general'

CUTOUT_EDGE = 1024       # px on the long side: sharp in the item page's frame (470 px high) at 2x, small on disk
MARGIN = 0.02            # of the object's long side, kept around it when trimming
MIN_MARGIN_PX = 4
ALPHA_SOLID = 8          # alpha above this counts as the object when finding its edges
WEBP_QUALITY = 80
WEBP_ALPHA_QUALITY = 90

# Turns an RGB photo into an RGBA one, the background transparent.
Remover = Callable[[Image.Image], Image.Image]


class PhotoProblem(Exception):
    """Something is wrong with the photo itself; trying again will not help."""


# --- the picture --------------------------------------------------------------------------------------------------

def trim_to_object(rgba: Image.Image, margin: float = MARGIN) -> Image.Image:
    """The picture cropped to its object (where alpha is over ALPHA_SOLID) with a small margin, kept inside the picture.
    PhotoProblem if nothing is left."""
    solid = rgba.getchannel('A').point(lambda a: 255 if a > ALPHA_SOLID else 0)
    box = solid.getbbox()
    if not box:
        raise PhotoProblem('Nothing was found to cut out in this photo')
    left, top, right, bottom = box
    pad = max(MIN_MARGIN_PX, round(max(right - left, bottom - top) * margin))
    return rgba.crop((max(0, left - pad), max(0, top - pad), min(rgba.width, right + pad), min(rgba.height, bottom + pad)))


def encode_webp(rgba: Image.Image, edge: int = CUTOUT_EDGE) -> bytes:
    """WebP with transparency, at most `edge` px on the long side, rebuilt from the pixels so no metadata rides along."""
    img = rgba.convert('RGBA')
    img.thumbnail((edge, edge), Image.Resampling.LANCZOS)
    clean = Image.frombytes('RGBA', img.size, img.tobytes())
    out = io.BytesIO()
    clean.save(out, 'WEBP', quality=WEBP_QUALITY, alpha_quality=WEBP_ALPHA_QUALITY, method=6)
    return out.getvalue()


def make_cutout(jpeg: bytes, remover: Remover) -> bytes:
    """The stored photo (never turned) with its background taken off, trimmed to the object, as WebP."""
    try:
        img = Image.open(io.BytesIO(jpeg), formats=['JPEG'])
        img = img.convert('RGB')
    except (OSError, SyntaxError, ValueError, EOFError, UnidentifiedImageError, Image.DecompressionBombError):
        raise PhotoProblem('The photo file could not be read') from None
    rgba = remover(img)
    if rgba.size != img.size:
        rgba = rgba.resize(img.size)
    return encode_webp(trim_to_object(rgba.convert('RGBA')))


def fake_remover(img: Image.Image) -> Image.Image:
    """A stand-in for the model, for --fake and the tests: no model, no cost. The background is taken to be the colour
    most of the photo's edge has (a thing shot on a plain table or sheet); everything clearly different from it is kept,
    softened a touch at the edge. When that finds nothing sensible (a busy background), an ellipse in the middle."""
    rgb = img.convert('RGB')
    small = rgb.copy()
    small.thumbnail((256, 256))
    w, h = small.size
    edge = [small.getpixel((x, y)) for x in range(w) for y in (0, h - 1)] + \
           [small.getpixel((x, y)) for y in range(h) for x in (0, w - 1)]
    bg = tuple(sorted(p[c] for p in edge)[len(edge) // 2] for c in range(3))
    diff = ImageChops.difference(rgb, Image.new('RGB', rgb.size, bg)).convert('L')
    mask = diff.point(lambda d: 255 if d > 40 else 0).filter(ImageFilter.MedianFilter(5))
    hist = mask.histogram()
    share = hist[255] / max(1, rgb.width * rgb.height)
    if not 0.02 <= share <= 0.95:
        mask = Image.new('L', rgb.size, 0)
        ImageDraw.Draw(mask).ellipse((rgb.width * 0.12, rgb.height * 0.1, rgb.width * 0.88, rgb.height * 0.9), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1))
    out = rgb.convert('RGBA')
    out.putalpha(mask)
    return out


def model_file(home: str = '') -> str | None:
    """Where rembg would load BiRefNet from (REMBG_HOME, else rembg's own default in your home folder), or None if the
    file isn't there. Never downloads."""
    if home:
        os.environ['REMBG_HOME'] = home
    from rembg.sessions.birefnet_general import BiRefNetSessionGeneral
    return BiRefNetSessionGeneral.resolve_existing(f'{MODEL}.onnx')


def rembg_remover(home: str = '') -> Remover:
    """BiRefNet through rembg, loaded once. rembg is imported here only (backend/requirements-cutouts.txt)."""
    if not model_file(home):
        from rembg.sessions.birefnet_general import BiRefNetSessionGeneral
        raise SystemExit(f'The {MODEL} model is not in {BiRefNetSessionGeneral.model_dir()}. Put birefnet-general.onnx '
                         'there, or set REMBG_HOME to the folder that holds models/birefnet-general/. '
                         'The worker does not download it (973 MB).')
    from rembg import new_session, remove
    session = new_session(MODEL)

    def cut(img: Image.Image) -> Image.Image:
        return remove(img, session=session)
    return cut


# --- the worker ---------------------------------------------------------------------------------------------------

class CutoutWorker:
    def __init__(self, db: Rest, storage: Storage, remover: Remover, *, name: str | None = None,
                 lease_seconds: float = LEASE_SECONDS, backoff_seconds: float = BACKOFF_SECONDS):
        self.db, self.storage, self.remover = db, storage, remover
        self.name = name or f'cutouts-{socket.gethostname()}-{os.getpid()}-{uuid.uuid4().hex[:6]}'
        self.lease_seconds = lease_seconds
        self.backoff_seconds = backoff_seconds

    @property
    def _lease(self) -> str:
        return f'{self.lease_seconds} seconds'

    async def run_once(self) -> bool:
        """Claims and cuts out one photo. False when nothing was waiting."""
        reaped = await self.db.rpc('fail_stale_cutouts', {'p_lease': self._lease})
        if reaped:
            logger.warning('%s cutout(s) failed: their worker stopped on the last try', reaped)
        rows = await self.db.rpc('claim_cutout', {'p_worker': self.name, 'p_lease': self._lease})
        if not rows:
            return False
        await self.handle(rows[0])
        return True

    async def run_forever(self, poll_seconds: float = POLL_SECONDS, stop_when_idle: bool = False) -> None:
        while True:
            try:
                busy = await self.run_once()
            except Exception:  # noqa: BLE001 - keep the worker alive; the photo's lease brings it back
                logger.exception('cutout worker %s: unexpected error; the claimed photo (if any) is retried after its lease',
                                 self.name)
                busy = False
            if busy:
                continue
            if stop_when_idle:
                return
            await asyncio.sleep(poll_seconds)

    async def handle(self, photo: dict) -> None:
        pid, owner = photo['id'], photo['owner_id']
        logger.info('photo %s: claimed for a cutout (try %s/%s)', pid, photo['attempts'], photo['max_attempts'])
        started = time.monotonic()
        try:
            if not photo['storage_path'].startswith(f'{owner}/'):
                logger.warning('photo %s: its file is not in its owner\'s folder; failed', pid)
                raise PhotoProblem("This photo's file does not belong to its owner")
            data = await self.storage.download(photo['storage_path'])
            webp = await asyncio.to_thread(make_cutout, data, self.remover)
        except PhotoProblem as e:
            await self._write(photo, {'cutout_status': 'failed', 'cutout_error': str(e)})
            return
        except StorageError as e:  # before DbError: it is a subclass
            if e.status in (400, 404):  # Storage answers a missing object with either
                await self._write(photo, {'cutout_status': 'failed', 'cutout_error': 'The photo file is missing'})
            else:
                await self._retry_or_fail(photo, f'Could not read the photo from storage (HTTP {e.status})')
            return
        except Exception as e:  # noqa: BLE001 - the model failing is worth another try
            logger.warning('photo %s: the cutout failed (%s)', pid, type(e).__name__)
            await self._retry_or_fail(photo, 'The cutout model failed')
            return

        path = f'{owner}/{pid}-cutout-{uuid.uuid4().hex[:12]}.webp'
        try:
            await self.storage.upload(path, webp, content_type='image/webp')
        except StorageError as e:
            await self._retry_or_fail(photo, f'Could not save the cutout (HTTP {e.status})')
            return
        wrote = await self._write(photo, {'cutout_status': 'done', 'cutout_path': path, 'cutout_error': None})
        if wrote is False:   # matched nothing: the file is no one's
            await self._remove(path, 'its photo was deleted or taken over')
        elif wrote is None:
            # The write failed (or its answer was lost). Nothing would ever clean this file up, so it goes; the photo comes
            # back after its lease and is cut again. In the rare case the write did land, the app shows the photo as taken
            # (a cutout that won't load falls back) until the cutout is made again.
            await self._remove(path, 'its done write failed')
        if not wrote:
            return
        old = photo.get('cutout_path')
        if old and old != path:
            await self._remove(old, 'replaced by a new cutout')
        logger.info('photo %s: cutout done in %.1f s, %d KB', pid, time.monotonic() - started, len(webp) // 1024)

    async def _remove(self, path: str, why: str) -> None:
        try:
            await self.storage.remove([path])
        except StorageError as e:
            logger.error('Orphaned cutout file %s (%s), and removing it failed: %s', path, why, e)

    async def _retry_or_fail(self, photo: dict, reason: str) -> None:
        if photo['attempts'] >= photo['max_attempts']:
            await self._write(photo, {'cutout_status': 'failed',
                                      'cutout_error': f'{reason}. Gave up after {photo["attempts"]} tries.'})
            return
        delay = self.backoff_seconds * 2 ** (photo['attempts'] - 1)
        run_after = datetime.now(timezone.utc) + timedelta(seconds=delay)
        await self._write(photo, {'cutout_status': 'queued', 'cutout_run_after': run_after.isoformat(),
                                  'cutout_error': f'{reason}; will retry'})

    async def _write(self, photo: dict, values: dict) -> bool | None:
        """Scoped to this photo, its owner and this worker's live claim. False if the claim was lost (nothing written);
        None if the database couldn't be reached (the photo comes back after its lease)."""
        try:
            rows = await self.db.update(
                'photos',
                {'id': f'eq.{photo["id"]}', 'owner_id': f'eq.{photo["owner_id"]}', 'cutout_locked_by': f'eq.{self.name}',
                 'cutout_status': 'eq.working', 'select': 'id'},
                {**values, 'cutout_locked_by': None, 'cutout_locked_at': None},
            )
        except DbError as e:
            logger.error('photo %s: could not write the cutout status (%s); it is retried after its lease', photo['id'], e.status)
            return None
        if not rows:
            logger.warning('photo %s: gone, or taken over by another worker; this result was dropped', photo['id'])
            return False
        logger.info('photo %s: %s%s', photo['id'], values['cutout_status'],
                    f' ({values["cutout_error"]})' if values.get('cutout_error') else '')
        return True


async def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog='python -m app.cutouts', description='Provenance cutout worker (no OpenAI)')
    ap.add_argument('--once', action='store_true', help='cut out everything waiting, then exit')
    ap.add_argument('--poll', type=float, default=POLL_SECONDS, help='seconds between checks when nothing waits')
    ap.add_argument('--fake', action='store_true',
                    help='a simple stand-in instead of the model; local Supabase only, for clicking through')
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    logging.getLogger('httpx').setLevel(logging.WARNING)

    settings = get_settings()
    if args.fake:
        # The worker claims ANY waiting photo, so stand-in cutouts must never reach a real library.
        if not settings.supabase_is_local:
            raise SystemExit('--fake runs against local Supabase only')
        remover: Remover = fake_remover
    else:
        started = time.monotonic()
        remover = rembg_remover(settings.rembg_home)
        logger.info('%s loaded in %.1f s', MODEL, time.monotonic() - started)
    async with httpx.AsyncClient(timeout=60) as http:
        worker = CutoutWorker(service_db(http), service_storage(http), remover)
        logger.info('cutout worker %s started%s, lease %ss', worker.name, ' with the FAKE cutter' if args.fake else '',
                    worker.lease_seconds)
        await worker.run_forever(poll_seconds=args.poll, stop_when_idle=args.once)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass  # a photo in flight goes back to the queue after its lease
