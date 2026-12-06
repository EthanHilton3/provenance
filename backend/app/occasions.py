"""Occasions: how you got things ("Christmas 2025", "Yard sale 11/13/24"). Private, so RLS does the access check.

S10 added the list and create, for the intake screen's "these are all from..." picker. S14b adds an occasion's page
(its things and the thank-yous still to send), rename, merge and delete. Deleting one keeps its things: the same-owner
key clears their occasion. CK2 adds the kinds graduation and shower and the occasion's thank-you switch (`thank_yous`):
left out when made, the database turns it on for weddings, showers and graduations and off for every other kind.
"""
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import db_for, storage_for
from .db import Rest
from .groupings import MAX_NAME, MergeInto, merged, things_with_photos
from .storage import Storage

router = APIRouter()

COLUMNS = 'id,name,kind,occurred_on,date_is_approximate,thank_yous,created_at'
Kind = Literal['holiday', 'birthday', 'wedding', 'shower', 'graduation', 'sale', 'trip', 'purchase', 'inherited', 'other']


class OccasionCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=MAX_NAME)
    kind: Kind = 'other'
    occurred_on: date | None = None
    date_is_approximate: bool = False
    thank_yous: bool | None = None   # None: the kind's default (on for weddings, showers and graduations)


class OccasionEdit(BaseModel):
    """Rename, or turn "Thank-yous for this occasion" on or off (CK2), or both."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=MAX_NAME)
    thank_yous: bool | None = None

    @model_validator(mode='after')
    def _something(self):
        if not {k for k in self.model_fields_set if getattr(self, k) is not None}:
            raise ValueError('nothing to change')
        return self


PAGE = 1000   # PostgREST's max_rows: a page never comes back cut short by the server


@router.get('/occasions')
async def list_occasions(db: Rest = Depends(db_for)):
    """Every occasion, most recent first, undated ones after the dated ones. Read a page at a time so Items' Occasion
    groups keep their names however many there are (S14b review: it used to stop at 500)."""
    out: list[dict] = []
    while True:
        page = await db.select('occasions', {'select': COLUMNS, 'order': 'occurred_on.desc.nullslast,created_at.desc,id',
                                             'limit': str(PAGE), 'offset': str(len(out))})
        out += page
        if len(page) < PAGE:
            return out


@router.post('/occasions', status_code=201)
async def create_occasion(body: OccasionCreate, db: Rest = Depends(db_for)):
    # owner_id is not sent: it defaults to auth.uid() and the RLS policy requires it to match.
    rows = await db.insert('occasions', body.model_dump(mode='json', exclude_none=True))
    return {k: rows[0].get(k) for k in COLUMNS.split(',')}


GONE = "That occasion isn't there any more."


@router.get('/occasions/{occasion_id}')
async def get_occasion(occasion_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The occasion and its things, newest first, with their main photos, givers and thank-you state."""
    rows = await db.select('occasions', {'select': COLUMNS, 'id': f'eq.{occasion_id}'})
    if not rows:
        raise HTTPException(404, detail={'message': GONE})
    things = await things_with_photos(db, storage, 'occasion_things', 'p_occasion_id', occasion_id)
    return {'occasion': rows[0], 'things': things}


@router.patch('/occasions/{occasion_id}')
async def edit_occasion(occasion_id: UUID, body: OccasionEdit, db: Rest = Depends(db_for)):
    """Its name, its thank-you switch, or both. The switch changes which of its things need a thank-you, unless a
    thing has its own choice (the rule is needs_thank_you() in the database)."""
    rows = await db.update('occasions', {'id': f'eq.{occasion_id}', 'select': COLUMNS},
                           body.model_dump(exclude_none=True))
    if not rows:
        raise HTTPException(404, detail={'message': GONE})
    return rows[0]


@router.delete('/occasions/{occasion_id}', status_code=204)
async def delete_occasion(occasion_id: UUID, db: Rest = Depends(db_for)):
    """Its things are kept, with no occasion."""
    rows = await db.delete('occasions', {'id': f'eq.{occasion_id}', 'select': 'id'})
    if not rows:
        raise HTTPException(404, detail={'message': GONE})


@router.post('/occasions/{occasion_id}/merge')
async def merge_occasion(occasion_id: UUID, body: MergeInto, db: Rest = Depends(db_for)):
    """Every thing from this occasion moves to `into`, then this one goes. {moved, into}."""
    moved = await merged(db.rpc('merge_occasions', {'p_keep': str(body.into), 'p_merged': str(occasion_id)}),
                         "One of the two occasions isn't there any more.", "An occasion can't be merged into itself.")
    return {'moved': moved, 'into': str(body.into)}
