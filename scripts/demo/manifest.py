"""The demo import's manifest: its format, and the checks that run before anything is written.

Nothing here touches the network or a database. `import_demo.py` and `backend/tests/test_demo_manifest.py` both use it,
so the committed sample and Ethan's real manifest (gitignored) are held to the same rules.

The format is written down in README.md in this folder. In short, one JSON file with people, occasions, items made by
hand, and intake jobs (a photo, or a stack of up to 4 photos of one item, plus the AI's recorded card, in its final
state). Dates are on or before today,
categories are paths in supabase/category_tree.json, attributes are fields of that category, every external id (a
barcode, a TMDB or Open Library work) carries the title and year it should answer with, and every card passes the
worker's own schema.
"""
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

ROOT = Path(__file__).resolve().parents[2]
for extra in (ROOT / 'backend', ROOT / 'scripts'):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator  # noqa: E402

from app import gtin  # noqa: E402
from app.ai import MAX_STACK, PROMPT_VERSION, Scene, card_model  # noqa: E402
from app.catalog import REF_RE, norm_title  # noqa: E402
from app.config import Settings  # noqa: E402
from app.items import Condition, Intent, ItemCreate  # noqa: E402
from app.occasions import Kind as OccasionKind  # noqa: E402
from build_category_migration import TREE, load_tree  # noqa: E402

REAL_MANIFEST = ROOT / 'scripts' / 'demo' / 'collection.json'      # gitignored: real names, prices, places
SAMPLE_MANIFEST = ROOT / 'scripts' / 'demo' / 'sample_collection.json'
INTAKE_DAILY_CAP = 200                                              # create_intake_jobs(): photos a day per user
MIN_TITLE = 4    # a barcode's expected title, normalised, is at least this long (or it matches almost anything)
UPC_PER_USER_DAILY = Settings.model_fields['upc_per_user_daily'].default

Key = Annotated[str, Field(pattern=r'^[a-z0-9][a-z0-9_.-]{0,62}$')]


class _M(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class PhotoRef(_M):
    file: str = Field(min_length=1, max_length=300)
    sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


class PersonE(_M):
    key: Key
    name: str = Field(min_length=1, max_length=200)
    relationship: str | None = Field(default=None, max_length=100)


class GroupE(_M):
    """G1: people who give together, as "Aunts and Uncles": 1 to 30 people (keys), in order."""
    key: Key
    name: str = Field(min_length=1, max_length=60)
    members: list[Key] = Field(min_length=1, max_length=30)


class GroupGift(_M):
    """A gift from some of a group's people (who was in it for this gift)."""
    group: Key
    people: list[Key] = Field(min_length=1, max_length=100)


class OccasionE(_M):
    key: Key
    name: str = Field(min_length=1, max_length=120)
    kind: OccasionKind = 'other'
    occurred_on: date | None = None
    date_is_approximate: bool = False


class BarcodeRef(_M):
    """A barcode the shared catalog answers. `title` must be inside the title the catalog gives (their titles carry
    extra words); `year` is checked only when the catalog states one (UPCitemdb does not)."""
    code: str
    title: str = Field(min_length=1, max_length=300)
    year: int | None = Field(default=None, ge=1000, le=3000)


class WorkRef(_M):
    """A TMDB or Open Library work: `ref` as the app writes it (tmdb_movie:129, ol_work:OL27482W). The catalog must
    answer with this title and year or the run stops."""
    ref: str
    title: str = Field(min_length=1, max_length=300)
    year: int = Field(ge=1000, le=3000)


class ReleaseRef(_M):
    """What the item shares with everyone: a barcode release, or a release of a catalog work, or of a box set's works
    (`works`, F5: its films in the box's order, each checked like `work`). Never both a barcode and its own title,
    format or edition: a barcode release has those empty (they stay on the item)."""
    barcode: BarcodeRef | None = None
    work: WorkRef | None = None
    works: list[WorkRef] | None = Field(default=None, min_length=2, max_length=50)
    title: str | None = Field(default=None, min_length=1, max_length=300)    # default: the item's name
    format: str | None = Field(default=None, max_length=100)
    edition: str | None = Field(default=None, max_length=100)
    if_similar: Literal['stop', 'decline'] = 'stop'   # decline = "mine is different": Ethan's answer, in advance

    @model_validator(mode='after')
    def _shape(self):
        if self.work is not None and self.works is not None:
            raise ValueError('a release takes one work or a set\'s works, not both')
        if self.barcode is None and self.work is None and self.works is None:
            raise ValueError('a release needs a barcode or a catalog work')
        if self.works is not None and len({w.ref for w in self.works}) != len(self.works):
            raise ValueError('a set lists each work once')
        if self.barcode is not None and (self.title or self.format or self.edition):
            raise ValueError('a barcode release takes its title from the catalog; keep format and edition on the item')
        return self

    def all_works(self) -> list[WorkRef]:
        return self.works or ([self.work] if self.work else [])


class ItemE(_M):
    key: Key
    name: str = Field(min_length=1, max_length=300)
    category: str = Field(min_length=1, max_length=200)     # a path: "Video Games > Games"
    source: str | None = Field(default=None, max_length=300)
    acquired_on: date | None = None
    date_is_approximate: bool = False
    condition_grade: Condition | None = None
    sealed: bool | None = None
    intent: Intent = 'keep'
    thank_you_sent: bool = False
    price_paid: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    location: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=5000)
    franchise: str | None = Field(default=None, max_length=300)
    brand: str | None = Field(default=None, max_length=300)
    signed_by: str | None = Field(default=None, max_length=300)
    attributes: dict[str, str | bool | int | float] = Field(default_factory=dict)
    occasion: Key | None = None
    # Who gave it (G1): `giver` is one person's key (as before); `givers` several, each a person's or a group's key
    # (a group gives its members) or {group, people} for some of them. One or the other, not both. `thank_you_sent`
    # marks every giver's thank-you sent.
    giver: Key | None = None
    givers: list[Key | GroupGift] = Field(default_factory=list, max_length=50)
    photos: list[PhotoRef] = Field(default_factory=list, max_length=20)
    release: ReleaseRef | None = None

    @model_validator(mode='after')
    def _one_way(self):
        if self.giver and self.givers:
            raise ValueError('an item lists giver or givers, not both')
        return self

    def giver_refs(self) -> list[str | GroupGift]:
        return [self.giver] if self.giver else list(self.givers)


class JobE(_M):
    """An intake job in its final state, with the card the AI recorded for its photos. Never queued.

    `photos`: the photos the AI read together, in order (the first is the main one): 1 to 4 of one item in single
    mode (a stack, P1), exactly 1 in group mode. The older `photo` (one photo) still reads, as a stack of one."""
    key: Key
    mode: Literal['single', 'group'] = 'single'
    state: Literal['done', 'needs_review', 'failed']
    photo: PhotoRef | None = None
    photos: list[PhotoRef] = Field(default_factory=list, max_length=MAX_STACK)
    occasion: Key | None = None
    barcode: str | None = None
    card: dict | None = None
    error: str | None = Field(default=None, max_length=500)
    prompt_version: int | None = None      # the intake prompt version that wrote the card, when known
    items: list[ItemE] = Field(default_factory=list, max_length=100)   # done: what was confirmed, edits applied

    @model_validator(mode='after')
    def _photos(self):
        if self.photo is not None:
            if self.photos:
                raise ValueError('a job lists photos[] or photo, not both')
            self.photos, self.photo = [self.photo], None
        if not self.photos:
            raise ValueError('a job needs its photos (photos[], each file and sha256)')
        if self.mode == 'group' and len(self.photos) > 1:
            raise ValueError('a group photo is one photo; only photos of one item can be stacked')
        return self

    @model_validator(mode='after')
    def _state(self):
        if self.state == 'failed':
            if not self.error or self.card is not None or self.items:
                raise ValueError('a failed job has an error, and no card or items')
        elif self.card is None:
            raise ValueError(f'a {self.state} job needs its recorded card')
        if self.state == 'needs_review' and self.items:
            raise ValueError('a job waiting for review has no items yet')
        if self.state == 'done' and not self.items:
            raise ValueError('a done job lists the items that were confirmed')
        if any(i.photos for i in self.items):
            raise ValueError("a done job's items get the job's photos; they list no photos of their own")
        if self.barcode is not None and self.mode != 'single':
            raise ValueError('a barcode goes with a single photo')
        return self


class Manifest(_M):
    schema_version: Literal[1]
    expected_email: str = Field(min_length=3, max_length=200)
    photos_dir: str = Field(min_length=1, max_length=300)      # relative to the manifest file, or absolute
    people: list[PersonE] = Field(default_factory=list)
    groups: list[GroupE] = Field(default_factory=list)
    occasions: list[OccasionE] = Field(default_factory=list)
    items: list[ItemE] = Field(default_factory=list)
    jobs: list[JobE] = Field(default_factory=list)

    def all_items(self) -> list[ItemE]:
        return [*self.items, *(i for j in self.jobs for i in j.items)]


# --- the category tree ---------------------------------------------------------------------------------------------

class Tree:
    """supabase/category_tree.json read the way the database has it: path -> its fields (inherited ones included)."""

    def __init__(self, path: Path = TREE):
        self.fields: dict[str, dict[str, dict]] = {}
        self.leaves: list[str] = []
        for top in load_tree(path)['top']:
            self.fields[top['name']] = top['_visible']
            if not top['children']:
                self.leaves.append(top['name'])
            for kid in top['children']:
                p = f'{top["name"]} > {kid["name"]}'
                self.fields[p] = kid['_visible']
                self.leaves.append(p)


def load(path: Path) -> tuple[Manifest | None, list[str]]:
    """The manifest, or the reasons it can't be read (one line each)."""
    try:
        raw = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        return None, [f'{path}: cannot read it as JSON ({e})']
    try:
        return Manifest.model_validate(raw), []
    except ValidationError as e:
        return None, [f'{".".join(str(p) for p in err["loc"])}: {err["msg"]}' for err in e.errors()]


def today_denver() -> date:
    """Today where Ethan is (America/Denver), so an item dated "today" is never a day in the future."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo('America/Denver')).date()
    except Exception:   # noqa: BLE001 - no tz database on this machine: UTC-7, the standard-time offset
        return (datetime.now(timezone.utc) - timedelta(hours=7)).date()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def photos_root(manifest: Manifest, manifest_path: Path) -> Path:
    p = Path(manifest.photos_dir)
    return p if p.is_absolute() else (Path(manifest_path).resolve().parent / p).resolve()


def card_problem(job: JobE, tree: Tree) -> str | None:
    """Why the recorded card is not valid for the worker's schema as it is now, or None. The category id is not in the
    manifest: the importer writes the target database's own id for the card's category path."""
    card = {k: v for k, v in (job.card or {}).items() if k != 'category_id'}
    try:
        if job.mode == 'single':
            card_model(tuple(tree.leaves)).model_validate(card)
        else:
            Scene.model_validate(card)
    except ValidationError as e:
        first = e.errors()[0]
        return f'the recorded card no longer matches the worker\'s schema ({".".join(str(p) for p in first["loc"])}: {first["msg"]}); record it again'
    if job.prompt_version is not None and job.prompt_version != PROMPT_VERSION:
        return f'the card was written by intake prompt v{job.prompt_version}, the app is on v{PROMPT_VERSION}; record it again'
    return None


def check(manifest: Manifest, *, manifest_path: Path | None = None, today: date | None = None,
          tree: Tree | None = None, check_files: bool = True) -> list[str]:
    """Every reason this manifest must not be imported, or []. Reads files only when `check_files` (their hashes)."""
    tree = tree or Tree()
    today = today or today_denver()
    errs: list[str] = []

    if '@' not in manifest.expected_email:
        errs.append('expected_email: not an email address')

    # keys: unique across people, occasions, items and jobs, and every reference points at one
    seen: dict[str, str] = {}
    for kind, entries in (('person', manifest.people), ('group', manifest.groups), ('occasion', manifest.occasions),
                          ('item', manifest.all_items()), ('job', manifest.jobs)):
        for e in entries:
            if e.key in seen:
                errs.append(f'{kind} "{e.key}": the key is already used by a {seen[e.key]}')
            seen[e.key] = kind
    people = {p.key for p in manifest.people}
    groups = {g.key for g in manifest.groups}
    occasions = {o.key: o for o in manifest.occasions}
    for g in manifest.groups:
        for m in g.members:
            if m not in people:
                errs.append(f'group "{g.key}": member "{m}" is not in people')
        if len(set(g.members)) != len(g.members):
            errs.append(f'group "{g.key}": someone is listed twice')

    def date_ok(where: str, d: date | None) -> None:
        if d is not None and d > today:
            errs.append(f'{where}: {d} is after today ({today})')

    for o in manifest.occasions:
        date_ok(f'occasion "{o.key}" occurred_on', o.occurred_on)

    barcodes: dict[str, str] = {}
    lookups = 0

    def check_item(i: ItemE, where: str) -> None:
        nonlocal lookups
        fields = tree.fields.get(i.category)
        if fields is None:
            errs.append(f'{where}: category "{i.category}" is not in category_tree.json (use "Parent > Child")')
        else:
            for key, value in i.attributes.items():
                f = fields.get(key)
                if f is None:
                    errs.append(f'{where}: attribute "{key}" is not a field of {i.category}')
                elif f['type'] == 'choice' and value not in f['options']:
                    errs.append(f'{where}: attribute {key}="{value}" is not one of its options {f["options"]}')
                elif f['type'] == 'number' and (isinstance(value, (bool, str))):
                    errs.append(f'{where}: attribute "{key}" is a number field')
                elif f['type'] == 'boolean' and not isinstance(value, bool):
                    errs.append(f'{where}: attribute "{key}" is a yes/no field')
                elif f['type'] == 'text' and not isinstance(value, str):
                    errs.append(f'{where}: attribute "{key}" is a text field')
        try:   # the API's own item model, so what passes here is accepted there
            ItemCreate.model_validate({'name': i.name, 'category_id': str(UUID(int=1)), 'source': i.source,
                                       'acquired_on': i.acquired_on, 'condition_grade': i.condition_grade,
                                       'price_paid': i.price_paid, 'location': i.location, 'notes': i.notes,
                                       'franchise': i.franchise, 'brand': i.brand, 'signed_by': i.signed_by,
                                       'attributes': i.attributes})
        except ValidationError as e:
            errs.append(f'{where}: {e.errors()[0]["loc"]}: {e.errors()[0]["msg"]}')
        date_ok(f'{where} acquired_on', i.acquired_on)
        if i.occasion and i.occasion not in occasions:
            errs.append(f'{where}: occasion "{i.occasion}" is not in occasions')
        if i.giver and i.giver not in people:
            errs.append(f'{where}: giver "{i.giver}" is not in people')
        for g in i.givers:
            if isinstance(g, str) and g not in people and g not in groups:
                errs.append(f'{where}: giver "{g}" is not in people or groups')
            elif isinstance(g, GroupGift):
                if g.group not in groups:
                    errs.append(f'{where}: group "{g.group}" is not in groups')
                for k in g.people:
                    if k not in people:
                        errs.append(f'{where}: giver "{k}" (with "{g.group}") is not in people')
        r = i.release
        if r:
            for w in r.all_works():   # a set lists its films, each checked, never a collection's ref
                if not REF_RE.match(w.ref) or w.ref.startswith('tmdb_collection:'):
                    errs.append(f'{where}: "{w.ref}" is not a catalog reference (tmdb_movie:N, tmdb_tv:N, ol_work:OLxxxW)')
            if r.barcode:
                try:
                    code = gtin.parse(r.barcode.code).code
                except gtin.BadBarcode as e:
                    errs.append(f'{where}: barcode {r.barcode.code}: {e}')
                else:
                    if code in barcodes:
                        errs.append(f'{where}: barcode {code} is also on {barcodes[code]}')
                    barcodes[code] = where
                    if len(norm_title(r.barcode.title)) < MIN_TITLE:
                        errs.append(f'{where}: barcode title "{r.barcode.title}" is too short to check the catalog title with')
                    lookups += 1

    for i in manifest.items:
        check_item(i, f'item "{i.key}"')
    for j in manifest.jobs:
        where = f'job "{j.key}"'
        if j.occasion and j.occasion not in occasions:
            errs.append(f'{where}: occasion "{j.occasion}" is not in occasions')
        if j.barcode:
            try:
                gtin.parse(j.barcode)
            except gtin.BadBarcode as e:
                errs.append(f'{where}: barcode {j.barcode}: {e}')
        if j.card is not None and (why := card_problem(j, tree)):
            errs.append(f'{where}: {why}')
        for i in j.items:
            check_item(i, f'{where} item "{i.key}"')

    job_photos = sum(len(j.photos) for j in manifest.jobs)
    if job_photos > INTAKE_DAILY_CAP:
        errs.append(f'{job_photos} job photos is over the intake cap of {INTAKE_DAILY_CAP} photos a day; split the manifest')
    if lookups > UPC_PER_USER_DAILY:
        errs.append(f'{lookups} barcodes could need a UPCitemdb lookup; the per-user daily limit is '
                    f'{UPC_PER_USER_DAILY}. Split the manifest across days')

    # photos: every file once, and the bytes are the ones the manifest was written for
    refs = ([(f'item "{i.key}"', p) for i in manifest.items for p in i.photos]
            + [(f'job "{j.key}"', p) for j in manifest.jobs for p in j.photos])
    by_hash: dict[str, str] = {}
    for where, p in refs:
        if p.sha256 in by_hash:
            errs.append(f'{where}: photo {p.file} has the same hash as the photo on {by_hash[p.sha256]}')
        by_hash[p.sha256] = where
    if check_files and manifest_path is not None:
        root = photos_root(manifest, manifest_path)
        for where, p in refs:
            f = (root / p.file).resolve()
            if root not in f.parents:
                errs.append(f'{where}: photo file {p.file} is outside the photos folder')
            elif not f.is_file():
                errs.append(f'{where}: photo file {f} does not exist')
            elif sha256_file(f) != p.sha256:
                errs.append(f'{where}: {p.file} does not match its sha256 (the file changed, or the manifest is wrong)')
    return errs
