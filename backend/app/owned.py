"""Already own it? (AO): before a card saves, which of MY items look like the thing on it.

One route for every place an item is added (the photo card, the barcode card, each row of the group grid, add by
hand): POST /api/items/owned with one candidate per card or row. Each candidate is checked by owned_matches() through
the user's own token, so Row Level Security (and the function's own owner_id = auth.uid()) keeps every other user's
items out, even with the same release or barcode. The answer is a question for the card, never a block: nothing here
writes, merges or skips. The ids go in the POST body, never in a URL (a long id list in a GET is a 414).

The card's words (a name the AI read off a photo, a typed name) are data: they are only compared, by pg_trgm, with
the owner's own item names. The close-name threshold is OWNED_NAME_THRESHOLD (config.py), provisional.
"""
import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .auth import db_for
from .catalog import FILM_REF_RE
from .config import get_settings
from .db import Rest
from .gtin import BadBarcode, parse

router = APIRouter()

MAX_CANDIDATES = 100   # a group photo's rows; one RPC each, a few at a time
MATCH_LIMIT = 5
PARALLEL = 6


class Candidate(BaseModel):
    """What a card knows so far. Any field may be missing; one with nothing to compare asks nothing."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str | None = Field(default=None, max_length=300)
    category_id: UUID | None = None
    release_id: UUID | None = None
    barcode: str | None = Field(default=None, max_length=20)
    work_refs: list[str] = Field(default_factory=list, max_length=20)   # catalog films picked on the card
    # The card's own intake job: items already saved from it (an earlier row of the same group photo, or this card
    # saved in another tab) are not "something you have" (AO review).
    exclude_job: UUID | None = None

    @field_validator('barcode')
    @classmethod
    def _canonical(cls, v: str | None) -> str | None:
        if not v:
            return None
        try:
            return parse(v).code
        except BadBarcode as e:
            raise ValueError(str(e)) from e

    @field_validator('work_refs')
    @classmethod
    def _refs(cls, v: list[str]) -> list[str]:
        if any(not FILM_REF_RE.match(r) for r in v):
            raise ValueError('not a catalog film, show or book')
        return list(dict.fromkeys(v))

    def asks(self) -> bool:
        return bool(self.release_id or self.barcode or self.work_refs or (self.name and self.category_id))

    def args(self, threshold: float) -> dict:
        return {
            'p_release_id': str(self.release_id) if self.release_id else None,
            'p_barcode': self.barcode,
            'p_work_refs': self.work_refs or None,
            'p_name': self.name or None,
            'p_category_id': str(self.category_id) if self.category_id else None,
            'p_threshold': threshold,
            'p_limit': MATCH_LIMIT,
            'p_exclude_job': str(self.exclude_job) if self.exclude_job else None,
        }


class OwnedCheck(BaseModel):
    model_config = ConfigDict(extra='forbid')
    candidates: list[Candidate] = Field(min_length=1, max_length=MAX_CANDIDATES)


KEEP = ('item_id', 'name', 'category_id', 'release_id', 'match', 'similarity', 'work_title', 'work_kind',
        'release_format', 'release_edition')


@router.post('/items/owned')
async def owned(body: OwnedCheck, db: Rest = Depends(db_for)):
    """{matches: [[match, ...] per candidate, in order]}: up to five of my items each, strongest first. A match is
    {item_id, name, match: release | barcode | work | name, similarity (name only), work_title, work_kind,
    release_format, release_edition (of my item's release)}."""
    threshold = get_settings().owned_name_threshold
    gate = asyncio.Semaphore(PARALLEL)

    async def one(c: Candidate) -> list[dict]:
        if not c.asks():
            return []
        async with gate:
            rows = await db.rpc('owned_matches', c.args(threshold))
        return [{k: r.get(k) for k in KEEP} for r in rows or []]

    return {'matches': await asyncio.gather(*(one(c) for c in body.candidates))}
