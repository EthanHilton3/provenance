"""People: who gave what (S14b). Private, so RLS does the access check.

The list carries each person's counts (things given, thank-yous still to send) from people_summaries(); a person's
page has their things; rename, merge and delete. Deleting a person keeps their things: the same-owner key clears the
giver.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .auth import db_for, storage_for
from .db import Rest
from .groupings import MAX_NAME, MergeInto, Rename, merged, things_with_photos
from .storage import Storage

router = APIRouter()

COLUMNS = 'id,name,relationship,created_at'
GONE = "That person isn't there any more."


class PersonCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=MAX_NAME)
    relationship: str | None = Field(default=None, max_length=MAX_NAME)


@router.get('/people')
async def list_people(db: Rest = Depends(db_for)):
    """By name, each with `things` (what they gave) and `thanks_to_send`."""
    return await db.rpc('people_summaries', {})


@router.post('/people', status_code=201)
async def create_person(body: PersonCreate, db: Rest = Depends(db_for)):
    # owner_id is not sent: it defaults to auth.uid() and the RLS policy requires it to match.
    rows = await db.insert('people', body.model_dump(exclude_none=True))
    return {k: rows[0].get(k) for k in COLUMNS.split(',')}


@router.get('/people/{person_id}')
async def get_person(person_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The person and the things they gave, newest first, with their main photos, occasions and thank-you state."""
    rows = await db.select('people', {'select': COLUMNS, 'id': f'eq.{person_id}'})
    if not rows:
        raise HTTPException(404, detail={'message': GONE})
    things = await things_with_photos(db, storage, 'person_things', 'p_person_id', person_id)
    return {'person': rows[0], 'things': things}


@router.patch('/people/{person_id}')
async def rename_person(person_id: UUID, body: Rename, db: Rest = Depends(db_for)):
    rows = await db.update('people', {'id': f'eq.{person_id}', 'select': COLUMNS}, {'name': body.name})
    if not rows:
        raise HTTPException(404, detail={'message': GONE})
    return rows[0]


@router.delete('/people/{person_id}', status_code=204)
async def delete_person(person_id: UUID, db: Rest = Depends(db_for)):
    """Their things are kept, with no giver."""
    rows = await db.delete('people', {'id': f'eq.{person_id}', 'select': 'id'})
    if not rows:
        raise HTTPException(404, detail={'message': GONE})


@router.post('/people/{person_id}/merge')
async def merge_person(person_id: UUID, body: MergeInto, db: Rest = Depends(db_for)):
    """Everything this person gave moves to `into`, then this person goes. {moved, into}."""
    moved = await merged(db.rpc('merge_people', {'p_keep': str(body.into), 'p_merged': str(person_id)}),
                         "One of the two people isn't there any more.", "A person can't be merged into themselves.")
    return {'moved': moved, 'into': str(body.into)}
