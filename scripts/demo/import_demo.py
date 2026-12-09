"""Adds a demo collection to an existing account through the app's own API. Never wipes, never changes a password.

    Set-Location backend
    ..\\.venv\\Scripts\\python ..\\scripts\\demo\\import_demo.py --dry-run                     # offline: checks, plan, nothing else
    ..\\.venv\\Scripts\\python ..\\scripts\\demo\\import_demo.py --dry-run --read-account      # signs in, reads, writes nothing
    ..\\.venv\\Scripts\\python ..\\scripts\\demo\\import_demo.py                               # the import (asks for the password)

The manifest is `scripts/demo/collection.json` (gitignored) unless a path is given; its format is in README.md here.
The backend runs in this process (no server, no port), signed in as the account's user, so every rule the app enforces
applies: row security, plain-value fields, barcode check digits, the duplicate-release check. This script itself uses the
service role only to insert intake jobs straight in their final state (so no worker ever claims them) and to delete a
job it has just made if linking its photo failed. The app's own routes use it for the shared catalog, as they always do.

It is safe to run again: whatever the account already holds is skipped (planner.py says how it decides), and a run that
stops partway is finished by running it again. It refuses to run against anything but a local Supabase unless
`--allow-remote` is given and the host name is typed back. It signs in with a password typed at run time (not stored);
the account's email must be the manifest's `expected_email`, checked before the first write and after the last.

For a walk at no cost on local Supabase: `--fake-catalogs` (the fake TMDB, Open Library and UPCitemdb of app/fake_*.py,
in this process; it also turns on `--fake-embeddings`, so nothing can reach OpenAI) and `--fake-embeddings`. Both refuse
any other target. "Local" here means the host is exactly localhost, 127.0.0.1 or ::1.
"""
import argparse
import asyncio
import getpass
import os
import sys
import time
import uuid
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

import httpx  # noqa: E402

import manifest as mf  # noqa: E402
import planner as pl  # noqa: E402

PASSWORD_ENV = 'PROVENANCE_IMPORT_PASSWORD'   # local targets only: for tests with a throwaway user
FAKE_ENV = {'TMDB_URL': 'http://fake-catalog/3', 'OPENLIBRARY_URL': 'http://fake-catalog/ol',
            'UPCITEMDB_URL': 'http://fake-upc/prod/trial/lookup', 'TMDB_API_KEY': 'fake-key-for-local'}
CONTENT_TYPES = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.heic': 'image/heic',
                 '.heif': 'image/heif', '.webp': 'image/webp'}


LOCAL_HOSTS = ('localhost', '127.0.0.1', '::1')
PAGE = 500       # PostgREST answers at most 1000 rows to one request, so every list is read in pages


def is_local(url: str) -> bool:
    """Exactly localhost, 127.0.0.1 or ::1 (not a prefix test: http://localhost.example.com is somebody's server)."""
    try:
        return urlparse(url).hostname in LOCAL_HOSTS
    except ValueError:
        return False


async def all_rows(db, table: str, params: dict) -> list[dict]:
    """Every row of a select, a page at a time (give it an `order`, so the pages do not overlap)."""
    rows, offset = [], 0
    while True:
        page = await db.select(table, {**params, 'limit': str(PAGE), 'offset': str(offset)})
        rows += page
        if len(page) < PAGE:
            return rows
        offset += PAGE


async def shielded(coro) -> None:
    """Runs a cleanup to the end even when the run is being cancelled (Ctrl+C), then lets the cancel go on."""
    await asyncio.shield(asyncio.ensure_future(coro))


class StopRun(Exception):
    """Something needs Ethan, not a retry. Whatever was written stays; running again continues."""


class ApiError(Exception):
    def __init__(self, method: str, path: str, status: int, body):
        detail = body.get('detail') if isinstance(body, dict) else body
        message = detail.get('message') if isinstance(detail, dict) else detail
        super().__init__(f'{method} {path} answered {status}: {message}')
        self.status, self.body = status, body


class Pacer:
    """UPCitemdb's limit is a few lookups a minute: wait between the lookups that really go out."""

    def __init__(self, gap: float):
        self.gap, self.ready_at = gap, 0.0

    async def before(self) -> None:
        wait = self.ready_at - time.monotonic()
        if wait > 0:
            print(f'    (waiting {wait:.0f} s before the next UPCitemdb lookup)')
            await asyncio.sleep(wait)

    def used(self) -> None:
        self.ready_at = time.monotonic() + self.gap


class Importer:
    def __init__(self, *, http, api, settings, manifest, manifest_path, pacer, email, password):
        self.http, self.api, self.settings, self.m = http, api, settings, manifest
        self.root = mf.photos_root(manifest, manifest_path)
        self.pacer, self.email, self.password = pacer, email, password
        self.session: dict = {}
        self.user_id = ''
        self.cat_ids: dict[str, str] = {}
        self.person_ids: dict[str, str] = {}
        self.occasion_ids: dict[str, str] = {}
        self.group_ids: dict = {}
        self.job_ids: dict[str, str] = {}
        self.releases: dict[tuple, str] = {}
        self.barcodes: dict[str, dict] = {}
        self.done = Counter()

    # --- signing in and talking to the app -------------------------------------------------------------------------

    async def sign_in(self) -> None:
        s = self.settings
        r = await self.http.post(f'{s.supabase_auth_url}/token', params={'grant_type': 'password'},
                                 headers={'apikey': s.supabase_anon_key.get_secret_value()},
                                 json={'email': self.email, 'password': self.password})
        if r.status_code != 200:
            raise StopRun(f'Sign-in failed (HTTP {r.status_code}). Nothing was changed.')
        self._keep(r.json())

    def _keep(self, body: dict) -> None:
        self.session = {'access': body['access_token'], 'refresh': body.get('refresh_token'),
                        'expires_at': time.time() + float(body.get('expires_in', 3600))}

    async def token(self) -> str:
        if self.session['expires_at'] - time.time() < 120 and self.session.get('refresh'):
            s = self.settings
            r = await self.http.post(f'{s.supabase_auth_url}/token', params={'grant_type': 'refresh_token'},
                                     headers={'apikey': s.supabase_anon_key.get_secret_value()},
                                     json={'refresh_token': self.session['refresh']})
            if r.status_code != 200:
                raise StopRun('The session could not be renewed; run again to continue.')
            self._keep(r.json())
        return self.session['access']

    async def call(self, method: str, path: str, **kw):
        r = await self.api.request(method, path, headers={'Authorization': f'Bearer {await self.token()}'}, **kw)
        body = r.json() if r.content else None
        if r.status_code >= 400:
            raise ApiError(method, path, r.status_code, body)
        return body

    async def rest(self):
        from app.db import user_db
        return user_db(self.http, await self.token())

    def service(self):
        from app.db import service_db
        return service_db(self.http)

    async def who(self) -> str:
        me = await self.call('GET', '/api/me')
        return me['email'] or ''

    async def check_email(self, when: str) -> None:
        got = await self.who()
        if got.casefold() != self.m.expected_email.casefold():
            raise StopRun(f'The signed-in account is not the manifest\'s expected_email ({when}). Stopping.')

    # --- reading the account ---------------------------------------------------------------------------------------

    async def shared_counts(self) -> dict:
        db = await self.rest()
        return {t: len(await all_rows(db, t, {'select': 'id', 'order': 'id'})) for t in ('releases', 'works')}

    async def read_existing(self) -> pl.Existing:
        cats = await self.call('GET', '/api/categories')
        by_id = {c['id']: c for c in cats}

        def path(c):
            parent = by_id.get(c.get('parent_id'))
            return f'{path(parent)} > {c["name"]}' if parent else c['name']

        self.cat_ids = {path(c): c['id'] for c in cats if c.get('owner_id') is None}
        paths = {c['id']: path(c) for c in cats}
        db = await self.rest()
        ex = pl.Existing()
        for o in await self.call('GET', '/api/occasions'):
            ex.occasions.add(pl.norm(o['name']))
            self.occasion_ids.setdefault(('name', pl.norm(o['name'])), o['id'])
        for p in await all_rows(db, 'people', {'select': 'id,name', 'order': 'id'}):
            ex.people.add(pl.norm(p['name']))
            self.person_ids.setdefault(('name', pl.norm(p['name'])), p['id'])
        for g in await self.call('GET', '/api/groups'):
            ex.groups.add(pl.norm(g['name']))
            self.group_ids.setdefault(('name', pl.norm(g['name'])), g['id'])
        for i in await all_rows(db, 'items', {'select': 'name,category_id,photos(id)', 'order': 'created_at,id'}):
            k = (pl.norm(i['name']), paths.get(i['category_id'], '?'))
            ex.items[k] += 1
            ex.item_photos.setdefault(k, []).append(len(i.get('photos') or []))
        now = time.time()
        for j in await all_rows(db, 'intake_jobs', {'select': 'id,status,usage,created_at,retried_at,photo_count,photos(id)',
                                                    'order': 'created_at,id'}):
            key = ((j.get('usage') or {}).get('import') or {}).get('key')
            if key:
                ex.jobs[key] = j['status']
                ex.job_photos[key] = len(j.get('photos') or [])
                self.job_ids[key] = j['id']
            for stamp in (j['created_at'], j.get('retried_at')):
                if stamp and now - _epoch(stamp) < 86400:
                    ex.intake_used_today += j.get('photo_count') or 1   # intake_photos_today(): a stack counts each photo
        return ex

    # --- writing ---------------------------------------------------------------------------------------------------

    def _bytes(self, ref: mf.PhotoRef) -> tuple[str, bytes, str]:
        f = self.root / ref.file
        data = f.read_bytes()
        if mf.sha256_file(f) != ref.sha256:
            raise StopRun(f'{ref.file} changed since the manifest was checked')
        return f.name, data, CONTENT_TYPES.get(f.suffix.lower(), 'application/octet-stream')

    async def upload(self, ref: mf.PhotoRef, item_id: str | None) -> dict:
        name, data, ctype = self._bytes(ref)
        path = f'/api/items/{item_id}/photos' if item_id else '/api/photos'
        return await self.call('POST', path, files={'file': (name, data, ctype)})

    def givers_payload(self, e: mf.ItemE) -> list[dict]:
        """G1: the item's givers as the app takes them: a person, a group (its members now), or some of a group."""
        out = []
        for g in e.giver_refs():
            if isinstance(g, mf.GroupGift):
                out.append({'group': self.group_ids[g.group], 'people': [self.person_ids[k] for k in g.people]})
            elif g in self.group_ids:
                out.append({'group': self.group_ids[g]})
            else:
                out.append({'person': self.person_ids[g]})
        return out

    def item_payload(self, e: mf.ItemE, release_id: str | None) -> dict:
        d = e.model_dump(mode='json', exclude={'key', 'category', 'occasion', 'giver', 'givers', 'thank_you_sent',
                                               'photos', 'release'}, exclude_none=True)
        d['category_id'] = self.cat_ids[e.category]
        if e.occasion:
            d['occasion_id'] = self.occasion_ids[e.occasion]
        if e.giver_refs():
            d['givers'] = self.givers_payload(e)
        if release_id:
            d['release_id'] = release_id
        return d

    async def mark_sent(self, e: mf.ItemE, made: dict) -> None:
        """`thank_you_sent`: every giver's thank-you, marked sent today through the app (one call, all or none)."""
        if not e.thank_you_sent or not made.get('givers'):
            return
        rows = [{'item': made['id'], 'person': g['person'], 'version': made['version']} for g in made['givers']]
        await self.call('POST', '/api/thank-yous', json={'rows': rows, 'sent': True, 'sent_on': mf.today_denver().isoformat()})

    async def add_group(self, g: mf.GroupE) -> None:
        row = await self.call('POST', '/api/groups', json={'name': g.name, 'members': [self.person_ids[k] for k in g.members]})
        self.group_ids[g.key] = row['id']

    async def add_person(self, p: mf.PersonE) -> None:
        db = await self.rest()
        row = await db.insert('people', {k: v for k, v in {'name': p.name, 'relationship': p.relationship}.items() if v})
        self.person_ids[p.key] = row[0]['id']

    async def add_occasion(self, o: mf.OccasionE) -> None:
        row = await self.call('POST', '/api/occasions', json=o.model_dump(mode='json', exclude={'key'}))
        self.occasion_ids[o.key] = row['id']

    async def add_item(self, e: mf.ItemE) -> None:
        release_id = await self.release_for(e)
        made = await self.call('POST', '/api/items', json=self.item_payload(e, release_id))
        try:
            await self.mark_sent(e, made)
            for ref in e.photos:
                await self.upload(ref, made['id'])
        except BaseException:   # Ctrl+C too: an item without its photos would be skipped by every later run
            await self._remove_item(made['id'], e.name)
            raise
        self.done['item added'] += 1
        print(f'  added item: {e.name}')

    async def _remove_item(self, item_id: str, name: str) -> None:
        try:
            await shielded(self.call('DELETE', f'/api/items/{item_id}'))
        except BaseException as e2:   # noqa: BLE001 - say so, and let the original error (or Ctrl+C) go on
            print(f'    could not remove the half-made item "{name}": {e2!r}')

    async def _remove_job(self, svc, job_id: str, photo_ids: list[str]) -> None:
        async def clean():
            await svc.delete('intake_jobs', {'id': f'eq.{job_id}', 'owner_id': f'eq.{self.user_id}'})
            for photo_id in photo_ids:
                await self.call('DELETE', f'/api/photos/{photo_id}')
        try:   # nothing may be left half-made: no job without its photo, no photo without a job
            await shielded(clean())
        except BaseException as e2:   # noqa: BLE001
            print(f'    could not clean up after a failed job: {e2!r}')

    async def add_job(self, j: mf.JobE, tree: mf.Tree) -> None:
        # Release checks first: a mismatch stops the run before anything is uploaded.
        releases = {i.key: await self.release_for(i) for i in j.items}
        card = None
        if j.card is not None:
            card = {k: v for k, v in j.card.items() if k != 'category_id'}
            if j.mode == 'single':
                if card['category'] not in self.cat_ids:
                    raise StopRun(f'job "{j.key}": the card\'s category "{card["category"]}" is not in this database')
                card['category_id'] = self.cat_ids[card['category']]
        job_id = str(uuid.uuid4())
        row = {'id': job_id, 'owner_id': self.user_id, 'mode': j.mode, 'card': card, 'error': j.error,
               'status': 'failed' if j.state == 'failed' else 'needs_review', 'max_attempts': 3,
               'attempts': 3 if j.state == 'failed' else 1, 'barcode': j.barcode,
               'occasion_id': self.occasion_ids[j.occasion] if j.occasion else None,
               'photo_count': len(j.photos),
               'usage': {'import': {'key': j.key, 'sha256': j.photos[0].sha256}}}
        svc = self.service()
        uploaded: list[str] = []
        try:
            for ref in j.photos:
                uploaded.append((await self.upload(ref, None))['id'])
            await svc.insert('intake_jobs', row)
            db = await self.rest()
            for n, pid in enumerate(uploaded):   # in the manifest's order: the first is the main photo
                await db.update('photos', {'id': f'eq.{pid}'}, {'intake_job_id': job_id, 'position': n})
        except BaseException:   # Ctrl+C too
            await self._remove_job(svc, job_id, uploaded)
            raise
        self.job_ids[j.key] = job_id
        self.done[f'job added ({j.state})'] += 1
        print(f'  added photo job {j.key}: {j.state}')
        if j.state == 'done':
            await self.confirm(j, releases)

    async def confirm(self, j: mf.JobE, releases: dict | None = None) -> None:
        releases = releases if releases is not None else {i.key: await self.release_for(i) for i in j.items}
        items = [self.item_payload(i, releases[i.key]) for i in j.items]
        out = await self.call('POST', f'/api/intake/jobs/{self.job_ids[j.key]}/confirm', json={'items': items})
        for e, made in zip(j.items, out['items']):
            if e.thank_you_sent and e.giver_refs():   # confirm returns the item rows; the givers are read back
                await self.mark_sent(e, await self.call('GET', f'/api/items/{made["id"]}'))
        self.done['job confirmed'] += 1
        print(f'    confirmed {len(out["items"])} item(s) through the app\'s confirm route')

    # --- the shared catalog ----------------------------------------------------------------------------------------

    async def release_for(self, e: mf.ItemE) -> str | None:
        r = e.release
        if r is None:
            return None
        key = (r.barcode.code if r.barcode else None, tuple(w.ref for w in r.all_works()), r.format, r.edition,
               r.title or e.name)
        if key not in self.releases:
            self.releases[key] = await (self._barcode_release(r) if r.barcode else self._work_release(r, e.name))
        return self.releases[key]

    async def verify_work(self, w: mf.WorkRef) -> dict:
        from app.catalog import Catalog, Unavailable, norm_title
        try:
            fact = await Catalog(self.service(), self.http, self.settings, self.user_id).work(w.ref)
        except Unavailable as e:
            raise StopRun(f'{w.ref}: the catalog could not be asked ({e}); run again later') from None
        except LookupError as e:
            raise StopRun(f'{w.ref}: {e}') from None
        if norm_title(fact.get('title')) != norm_title(w.title) or fact.get('year') != w.year:
            raise StopRun(f'{w.ref} is "{fact.get("title")}" ({fact.get("year")}) in the catalog, but the manifest '
                          f'expects "{w.title}" ({w.year}). Fix the manifest; nothing shared was written for it.')
        return fact

    async def lookup_barcode(self, b: mf.BarcodeRef) -> dict:
        """The shared release for a barcode, whose title and year must be the manifest's. Looked up once per run."""
        from app import gtin
        from app.catalog import norm_title
        code = gtin.parse(b.code).code
        if code in self.barcodes:
            return self.barcodes[code]
        wanted = norm_title(b.title)
        if len(wanted) < mf.MIN_TITLE:
            raise StopRun(f'Barcode {code}: the manifest title "{b.title}" is too short to check anything with')
        db = await self.rest()
        if not await db.select('releases', {'select': 'id', 'barcode': f'eq.{code}'}):
            await self.pacer.before()
        res = await self.call('POST', '/api/barcodes/lookup', json={'code': code})
        if res['source'] == 'upcitemdb':
            self.pacer.used()
        if res['status'] != 'found':
            raise StopRun(f'Barcode {code}: the catalog answered "{res["status"]}"'
                          + (f' ({res["message"]})' if res.get('message') else '') + '. Nothing was chosen for it.')
        rel = res['release']
        if wanted not in norm_title(rel['title']):
            raise StopRun(f'Barcode {code} is "{rel["title"]}" in the catalog, but the manifest expects a title with '
                          f'"{b.title}". Fix the manifest.')
        if b.year and rel.get('release_year') and rel['release_year'] != b.year:
            raise StopRun(f'Barcode {code}: the catalog says {rel["release_year"]}, the manifest {b.year}.')
        self.barcodes[code] = rel
        return rel

    async def _barcode_release(self, r: mf.ReleaseRef) -> str:
        code = r.barcode.code
        rel = await self.lookup_barcode(r.barcode)
        wanted = [w.ref for w in r.all_works()]
        if wanted:
            for w in r.all_works():
                await self.verify_work(w)
            current = rel.get('works') or ([rel['work']] if rel.get('work') else [])
            if not current:
                link = {'ref': wanted[0]} if len(wanted) == 1 else {'refs': wanted}
                out = await self.call('POST', f'/api/releases/{rel["id"]}/work', json=link)
                if not out['linked']:
                    raise StopRun(f'Barcode {code} got another work while this ran; run again.')
            elif [w.get('catalog_ref') for w in current] != wanted:
                have = ', '.join(f'"{w.get("title")}"' for w in current)
                raise StopRun(f'Barcode {code} is already linked to {have}, not {", ".join(wanted)}.')
        return rel['id']

    async def _work_release(self, r: mf.ReleaseRef, item_name: str) -> str:
        from app.catalog import norm_title
        from app.embeddings import norm_edition, norm_format
        wanted = [w.ref for w in r.all_works()]
        for w in r.all_works():
            await self.verify_work(w)
        want_format, want_edition = norm_format(r.format), norm_edition(r.edition)
        db = await self.rest()
        title = norm_title(r.title or item_name)
        works = await db.select('works', {'select': 'id', 'catalog_ref': f'eq.{wanted[0]}'})
        if works:
            # Only a release this import would have made itself is reused: no barcode (a barcode release is somebody's
            # product), exactly these works in this order (one film, or a box set's films), and this title. Anything
            # else near it is a question for POST /api/releases, whose "similar" answer stops the run, and a release
            # Ethan declined stays declined.
            links = await db.select('release_works', {'select': 'release_id,releases(id,title,format,edition,barcode)',
                                                      'work_id': f'eq.{works[0]["id"]}'})
            ids = [(link.get('releases') or {}).get('id') for link in links]
            lists: dict[str, list] = {}
            if ids:
                rows = await db.select('release_works', {'select': 'release_id,position,works(catalog_ref)',
                                                         'release_id': f'in.({",".join(i for i in ids if i)})'})
                for row in sorted(rows, key=lambda x: (x.get('position') is None, x.get('position') or 0)):
                    lists.setdefault(row['release_id'], []).append((row.get('works') or {}).get('catalog_ref'))
            for link in links:
                rel = link.get('releases') or {}
                if (rel.get('barcode') is None and lists.get(rel.get('id')) == wanted and norm_title(rel.get('title')) == title
                        and norm_format(rel.get('format')) == want_format and norm_edition(rel.get('edition')) == want_edition):
                    return rel['id']
        work = {'ref': wanted[0]} if len(wanted) == 1 else {'refs': wanted}
        body = {'title': r.title or item_name, 'format': r.format, 'edition': r.edition, 'work': work}
        body = {k: v for k, v in body.items() if v}
        out = await self.call('POST', '/api/releases', json=body)
        if out['status'] == 'similar' and r.if_similar == 'decline':
            out = await self.call('POST', '/api/releases', json={**body, 'declined': [s['id'] for s in out['similar']]})
        if out['status'] in ('created', 'existing'):
            return out['release']['id']
        if out['status'] == 'similar':
            near = '; '.join(f'"{s["title"]}" ({s.get("format")})' for s in out['similar'])
            raise StopRun(f'"{body["title"]}" looks like a release that is already shared: {near}. That is a question '
                          'for you. Set "if_similar": "decline" in the manifest if yours is different.')
        raise StopRun(f'The duplicate check could not run for "{body["title"]}": {out.get("message")}')

    # --- the whole run ---------------------------------------------------------------------------------------------

    def planned(self, plan: pl.Plan) -> tuple[list[mf.ItemE], list[mf.JobE]]:
        """The items and jobs the plan will write (or finish), as manifest entries."""
        items = {i.key: i for i in self.m.items}
        jobs = {j.key: j for j in self.m.jobs}
        todo_items, todo_jobs = [], []
        for s in plan.steps:
            if s.action == 'skip' or s.kind not in ('item', 'job'):
                continue
            if s.kind == 'item':
                todo_items.append(items[s.key])
            else:
                todo_jobs.append(jobs[s.key])
        return todo_items, todo_jobs

    async def preflight(self, plan: pl.Plan) -> None:
        """Everything that can be checked without writing a private row is checked first, so a wrong id stops the run at
        the start: every category path exists in this database, every catalog work matches its title and year, and
        every barcode answers with its title (a barcode lookup can make one shared release of that real code, a
        catalog fact, but no row of the account's is written yet)."""
        items, jobs = self.planned(plan)
        wanted = items + [i for j in jobs for i in j.items]
        missing = ({i.category for i in wanted} | {j.card['category'] for j in jobs if j.mode == 'single' and j.card}) - set(self.cat_ids)
        if missing:
            raise StopRun('These categories are not in this database (is it migrated to the category tree?): '
                          + ', '.join(f'"{c}"' for c in sorted(missing)) + '. Nothing was written.')
        barcodes = {i.release.barcode.code: i.release.barcode for i in wanted if i.release and i.release.barcode}
        works = {w.ref: w for i in wanted if i.release for w in i.release.all_works()}
        for w in works.values():
            await self.verify_work(w)
        for b in barcodes.values():
            await self.lookup_barcode(b)

    async def execute(self, plan: pl.Plan, tree: mf.Tree) -> None:
        people = {p.key: p for p in self.m.people}
        groups = {g.key: g for g in self.m.groups}
        occasions = {o.key: o for o in self.m.occasions}
        items = {i.key: i for i in self.m.items}
        jobs = {j.key: j for j in self.m.jobs}
        for s in plan.steps:
            if s.kind == 'person':
                if s.action == 'add':
                    await self.add_person(people[s.key])
                else:
                    self.person_ids[s.key] = self.person_ids[('name', pl.norm(people[s.key].name))]
            elif s.kind == 'group':
                if s.action == 'add':
                    await self.add_group(groups[s.key])
                else:
                    self.group_ids[s.key] = self.group_ids[('name', pl.norm(groups[s.key].name))]
            elif s.kind == 'occasion':
                if s.action == 'add':
                    await self.add_occasion(occasions[s.key])
                else:
                    self.occasion_ids[s.key] = self.occasion_ids[('name', pl.norm(occasions[s.key].name))]
            elif s.action == 'skip':
                self.done[f'{s.kind} skipped'] += 1
            elif s.kind == 'item':
                await self.add_item(items[s.key])
            elif s.action == 'resume':
                await self.confirm(jobs[s.key])
            else:
                await self.add_job(jobs[s.key], tree)

    async def report(self) -> None:
        db = await self.rest()
        cats = {c['id']: c['name'] for c in await self.call('GET', '/api/categories')}
        by_cat = Counter(cats.get(i['category_id'], '?') for i in await all_rows(db, 'items', {'select': 'category_id', 'order': 'id'}))
        statuses = Counter(j['status'] for j in await all_rows(db, 'intake_jobs', {'select': 'status', 'order': 'id'}))
        photos = len(await all_rows(db, 'photos', {'select': 'id', 'order': 'id'}))
        print('Account now: ' + f'{sum(by_cat.values())} items in {len(by_cat)} categories, {photos} photos, '
              + ', '.join(f'{n} {s}' for s, n in sorted(statuses.items())) + ' jobs')
        print('  items per category: ' + '; '.join(f'{c} {n}' for c, n in sorted(by_cat.items())))


def _epoch(stamp: str) -> float:
    from datetime import datetime
    return datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()


def confirm_remote(host: str, ask=input) -> bool:
    """The typed confirmation for a target that is not local: the host name, character for character."""
    return ask(f'This is NOT a local database. Type the host ({host}) to go on: ').strip() == host


def check_target(settings, args, ask=input) -> str | None:
    """Why this target must not be used, or None. Also prints where it points."""
    host = urlparse(settings.supabase_url).netloc
    local = is_local(settings.supabase_url)
    print(f'Target Supabase: {host} ({"local" if local else "REMOTE"})')
    if local:
        return None
    if args.fake_catalogs or args.fake_embeddings:
        return 'The fakes are for a local database only.'
    if not args.allow_remote:
        return 'Refusing: this is not a local database. Use --allow-remote only for the cloud import, with Ethan\'s yes.'
    if not confirm_remote(host, ask):
        return 'The host was not typed back correctly. Nothing was changed.'
    return None


def parse(argv) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description='Add a demo collection to an account, through the app\'s own API.')
    ap.add_argument('manifest', nargs='?', default=str(mf.REAL_MANIFEST), help='default: scripts/demo/collection.json')
    ap.add_argument('--dry-run', action='store_true', help='check the manifest, hash the photos, print the plan; write nothing')
    ap.add_argument('--read-account', action='store_true', help='with --dry-run: sign in and read the account (still no writes)')
    ap.add_argument('--allow-remote', action='store_true', help='allow a target that is not local (asks you to type the host)')
    ap.add_argument('--fake-catalogs', action='store_true', help='local only: the fake TMDB, Open Library and UPCitemdb')
    ap.add_argument('--fake-embeddings', action='store_true', help='local only: fake vectors for the duplicate check')
    ap.add_argument('--upc-gap', type=float, default=13.0, help='seconds between UPCitemdb lookups (default 13)')
    ns = ap.parse_args(argv)
    if ns.fake_catalogs:
        ns.fake_embeddings = True    # the fake catalogs never go with real vectors: nothing may reach OpenAI
    return ns


async def run(args, m: mf.Manifest, path: Path) -> int:
    if args.fake_catalogs:
        os.environ.update(FAKE_ENV)
    if args.fake_embeddings:
        os.environ.update(EMBEDDINGS_FAKE='true', OPENAI_API_KEY='')   # no key, so nothing can reach OpenAI
    from app.config import get_settings
    from app.db import DbError
    settings = get_settings()
    if why := check_target(settings, args):
        print(why)
        return 2
    password = os.environ.get(PASSWORD_ENV) if is_local(settings.supabase_url) else None
    if not password:
        password = getpass.getpass(f'Password for {m.expected_email} (typed, not stored): ')

    from app.main import app
    mounts = {}
    if args.fake_catalogs:
        from app import fake_catalog, fake_upc
        mounts = {'http://fake-catalog': httpx.ASGITransport(app=fake_catalog.app),
                  'http://fake-upc': httpx.ASGITransport(app=fake_upc.app)}
    async with httpx.AsyncClient(timeout=60, mounts=mounts) as http:
        app.state.http = http
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://provenance.local',
                                     timeout=300) as api:
            imp = Importer(http=http, api=api, settings=settings, manifest=m, manifest_path=path,
                           pacer=Pacer(0 if args.fake_catalogs else args.upc_gap), email=m.expected_email, password=password)
            try:
                await imp.sign_in()
                imp.user_id = (await imp.call('GET', '/api/me'))['id']
                await imp.check_email('before')
                existing = await imp.read_existing()
                plan = pl.plan(m, existing)
                print(pl.render(plan, m))
                if plan.problems:
                    print('Not importing: fix the problems above first.')
                    return 2
                if args.dry_run:
                    print('Dry run: nothing was written.')
                    return 0
                before = await imp.shared_counts()   # before preflight: its barcode lookups can add releases
                await imp.preflight(plan)
                await imp.execute(plan, mf.Tree())
                await imp.check_email('after')
                after = await imp.shared_counts()
                print('\nThis run: ' + (', '.join(f'{n} {what}' for what, n in sorted(imp.done.items())) or 'nothing to do'))
                print(f'Shared rows: releases {before["releases"]} -> {after["releases"]}, works {before["works"]} -> {after["works"]}')
                await imp.report()
            except (StopRun, ApiError, DbError, httpx.HTTPError) as e:
                print(f'\nSTOPPED: {e}\nWhatever was written stays; running again continues from there.')
                return 1
    return 0


def main(argv=None) -> int:
    args = parse(argv)
    path = Path(args.manifest)
    if args.read_account and not args.dry_run:
        print('--read-account goes with --dry-run.')
        return 2
    m, errs = mf.load(path)
    if m is not None:
        errs = mf.check(m, manifest_path=path)
    if errs:
        print(f'{path} is not ready to import:')
        for e in errs:
            print(f'  - {e}')
        return 2
    print(f'{path}: valid ({len(m.people)} people, {len(m.occasions)} occasions, {len(m.items)} items, {len(m.jobs)} photo jobs; photos match their hashes)')
    if args.dry_run and not args.read_account:
        plan = pl.plan(m, pl.Existing())
        print('Offline dry run, assuming an empty account (no network, nothing written):')
        print(pl.render(plan, m))
        return 2 if plan.problems else 0
    try:
        return asyncio.run(run(args, m, path))
    except KeyboardInterrupt:
        print('\nInterrupted. A half-made item or job was cleaned up; running again continues.')
        return 130


if __name__ == '__main__':
    sys.exit(main())
