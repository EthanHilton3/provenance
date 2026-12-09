"""What the import will do, worked out from the manifest and what the account already holds.

Pure: no network, no database. `import_demo.py` reads the account into `Existing`, asks for a `Plan`, prints it, and (unless
it is a dry run) carries it out. The rules that make the import add-only and repeatable live here, so they are tested
with stubs (backend/tests/test_demo_manifest.py):

* a person, group or occasion is skipped when one with the same name (any case or spacing) is already there (a group
  already there keeps the people it has);
* an item is skipped when the account already has an item with the same name in the same category, counted: two
  manifest entries for two copies need two existing items to be skipped;
* an item already there with fewer photos than the manifest lists, or a job left with no photo, is a problem: a run
  stopped between making it and uploading its photo, and skipping it would leave it that way for good;
* a job is skipped when a job with its key is already there (the importer writes the key into the job's `usage`), and
  finished off (confirmed) if it was left waiting for review while the manifest says done;
* a done job whose items are all there already is skipped; only some of them there is a problem, not a guess.
"""
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from manifest import INTAKE_DAILY_CAP, ItemE, JobE, Manifest


def norm(text: str | None) -> str:
    return re.sub(r'\s+', ' ', (text or '').strip()).casefold()


@dataclass
class Existing:
    """What the signed-in account holds now (empty for an offline dry run)."""
    people: set[str] = field(default_factory=set)                 # normalized names
    groups: set[str] = field(default_factory=set)                 # normalized names (G1)
    occasions: set[str] = field(default_factory=set)              # normalized names
    items: Counter = field(default_factory=Counter)               # (normalized name, category path) -> how many
    jobs: dict[str, str] = field(default_factory=dict)            # manifest key -> the job's status
    item_photos: dict = field(default_factory=dict)               # (name, category) -> photo count of each such item
    job_photos: dict[str, int] = field(default_factory=dict)      # manifest key -> photos still on the job
    intake_used_today: int = 0                                    # photos sent to intake in the last day


@dataclass
class Step:
    kind: str                # person, group, occasion, item, job
    key: str
    action: str              # add, skip, resume (confirm a job left waiting)
    why: str = ''


@dataclass
class Plan:
    steps: list[Step] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    barcodes: list[str] = field(default_factory=list)             # barcode lookups that may reach UPCitemdb
    work_refs: list[str] = field(default_factory=list)            # catalog works to verify

    def count(self, kind: str, action: str) -> int:
        return sum(1 for s in self.steps if s.kind == kind and s.action == action)

    def summary(self) -> str:
        parts = []
        for kind in ('person', 'group', 'occasion', 'item', 'job'):
            add, skip, resume = (self.count(kind, a) for a in ('add', 'skip', 'resume'))
            if add or skip or resume:
                parts.append(f'{PLURAL[kind]}: {add} to add, {skip} skipped' + (f', {resume} to finish' if resume else ''))
        return '; '.join(parts) or 'nothing in the manifest'


PLURAL = {'person': 'people', 'group': 'groups', 'occasion': 'occasions', 'item': 'items', 'job': 'photo jobs'}


def _unit_date(manifest: Manifest, unit: ItemE | JobE) -> date | None:
    """When a unit was acquired, for oldest-first insertion: its own date, else its occasion's."""
    occasions = {o.key: o for o in manifest.occasions}
    items = [unit] if isinstance(unit, ItemE) else unit.items
    dates = []
    for i in items:
        d = i.acquired_on or (occasions[i.occasion].occurred_on if i.occasion in occasions else None)
        if d:
            dates.append(d)
    if not dates and isinstance(unit, JobE) and unit.occasion in occasions:
        dates.append(occasions[unit.occasion].occurred_on)
    return min((d for d in dates if d), default=None)


def order_units(manifest: Manifest) -> list[ItemE | JobE]:
    """Hand-made items and jobs together, oldest first, so "recently added" reads right. Undated ones go first (they
    are not new), and the manifest's own order breaks ties."""
    units = [*manifest.items, *manifest.jobs]
    indexed = list(enumerate(units))
    indexed.sort(key=lambda p: (_unit_date(manifest, p[1]) is not None, _unit_date(manifest, p[1]) or date.min, p[0]))
    return [u for _, u in indexed]


def plan(manifest: Manifest, existing: Existing, *, intake_cap: int = INTAKE_DAILY_CAP) -> Plan:
    out = Plan()
    for p in manifest.people:
        out.steps.append(Step('person', p.key, 'skip', 'a person with this name is already there')
                         if norm(p.name) in existing.people else Step('person', p.key, 'add'))
    for g in manifest.groups:
        out.steps.append(Step('group', g.key, 'skip', 'a group with this name is already there')
                         if norm(g.name) in existing.groups else Step('group', g.key, 'add'))
    for o in manifest.occasions:
        out.steps.append(Step('occasion', o.key, 'skip', 'an occasion with this name is already there')
                         if norm(o.name) in existing.occasions else Step('occasion', o.key, 'add'))

    left = Counter(existing.items)        # existing items not yet matched to a manifest entry
    photo_counts = {k: sorted(v, reverse=True) for k, v in existing.item_photos.items()}

    def take(i: ItemE, owned: bool = False) -> tuple[bool, int | None]:
        """(the account already holds this item, its photo count if known), and uses one of them up. `owned`: it came
        from an imported job, so the one with the fewest photos is its (a hand-made twin then gets the best match)."""
        k = (norm(i.name), i.category)
        if left[k] <= 0:
            return False, None
        left[k] -= 1
        counts = photo_counts.get(k)
        return True, (counts.pop(-1 if owned else 0) if counts else None)

    # Items that belong to jobs imported earlier are spoken for first, so a hand-made item of the same name and
    # category is not mistaken for them (or the other way round) whichever comes first in the order below.
    for u in manifest.jobs:
        if existing.jobs.get(u.key) == 'done':
            for i in u.items:
                take(i, owned=True)

    new_jobs = 0      # intake photos the new jobs count toward the daily cap (a stack counts each photo)
    for u in order_units(manifest):
        if isinstance(u, ItemE):
            there, photos = take(u)
            if there:
                out.steps.append(Step('item', u.key, 'skip', 'an item with this name and category is already there'))
                if photos is not None and photos < len(u.photos):
                    out.problems.append(
                        f'item "{u.key}": the account already has it with {photos} photo(s), the manifest lists '
                        f'{len(u.photos)}. A stopped run may have left it without its photos. Add them in the app, or '
                        'take the item out of the manifest; the import will not guess')
            else:
                out.steps.append(Step('item', u.key, 'add'))
                _note_release(out, u)
            continue
        status = existing.jobs.get(u.key)
        if status is not None:
            have = existing.job_photos.get(u.key, len(u.photos))
            if status in ('needs_review', 'failed') and have < len(u.photos):
                out.problems.append(f'job "{u.key}": it is in the account with {have} of its {len(u.photos)} photo(s) '
                                    '(a stopped run); discard it in the app and run again')
                out.steps.append(Step('job', u.key, 'skip', 'photos missing (see problems)'))
                continue
            if status == 'needs_review' and u.state == 'done':
                out.steps.append(Step('job', u.key, 'resume', 'imported before but not confirmed: confirm it now'))
                for i in u.items:
                    _note_release(out, i)
            else:
                out.steps.append(Step('job', u.key, 'skip', f'already imported (status: {status})'))
            continue
        present = [take(i)[0] for i in u.items]
        if present and all(present):
            out.steps.append(Step('job', u.key, 'skip', 'its items are already there'))
            continue
        if any(present):
            out.problems.append(f'job "{u.key}": some of its items are already in the account and some are not; '
                                'the import will not guess. Remove it from the manifest or the item from the account')
            out.steps.append(Step('job', u.key, 'skip', 'ambiguous (see problems)'))
            continue
        out.steps.append(Step('job', u.key, 'add'))
        new_jobs += len(u.photos)
        for i in u.items:
            _note_release(out, i)

    if existing.intake_used_today + new_jobs > intake_cap:
        out.problems.append(f'{new_jobs} new intake photos on top of {existing.intake_used_today} in the last day is over the '
                            f'cap of {intake_cap} photos a day; run again tomorrow')
    return out


def _note_release(out: Plan, i: ItemE) -> None:
    r = i.release
    if not r:
        return
    if r.barcode:
        out.barcodes.append(r.barcode.code)
    out.work_refs += [w.ref for w in r.all_works()]


def render(out: Plan, manifest: Manifest) -> str:
    lines = [out.summary()]
    names = {**{p.key: p.name for p in manifest.people}, **{g.key: g.name for g in manifest.groups},
             **{o.key: o.name for o in manifest.occasions},
             **{i.key: i.name for i in manifest.all_items()}, **{j.key: f'{j.key} ({j.state}, {", ".join(p.file for p in j.photos)})' for j in manifest.jobs}}
    for s in out.steps:
        lines.append(f'  {s.action.upper():6} {s.kind:8} {names.get(s.key, s.key)}' + (f'  ({s.why})' if s.why else ''))
    if out.barcodes:
        lines.append(f'  barcode lookups that may reach UPCitemdb: up to {len(set(out.barcodes))} (paced)')
    if out.work_refs:
        lines.append(f'  catalog works to check against their title and year: {len(set(out.work_refs))}')
    for p in out.problems:
        lines.append(f'  PROBLEM: {p}')
    return '\n'.join(lines)
