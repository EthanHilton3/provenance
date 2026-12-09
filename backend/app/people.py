"""People: who gave what (S14b). Private, so RLS does the access check.

The list carries each person's counts from people_summaries(): `things` (every gift they are a giver of), `from_them`
(alone or beside other people), `with_group` (as one of a group, G1) and `thanks_to_send`. A person's page has their
things and the groups they are in; rename, merge and delete. Deleting a person keeps their things: only their giver
rows and their places in groups go.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .auth import db_for, storage_for
from .db import DbError, Rest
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
    """The person, the groups they are in (`groups`: [{id, name}] by name), and the things they gave (alone or with a
    group), newest first, with their main photos, occasions and every giver's thank-you."""
    rows = await db.select('people', {'select': COLUMNS, 'id': f'eq.{person_id}'})
    if not rows:
        raise HTTPException(404, detail={'message': GONE})
    things = await things_with_photos(db, storage, 'person_things', 'p_person_id', person_id)
    places = await db.select('people_group_members', {'select': 'group:people_groups(id,name)',
                                                       'person_id': f'eq.{person_id}'})
    groups = sorted((p['group'] for p in places if p.get('group')), key=lambda g: (g['name'].casefold(), g['id']))
    return {'person': rows[0], 'groups': groups, 'things': things}


@router.patch('/people/{person_id}')
async def rename_person(person_id: UUID, body: Rename, db: Rest = Depends(db_for)):
    rows = await db.update('people', {'id': f'eq.{person_id}', 'select': COLUMNS}, {'name': body.name})
    if not rows:
        raise HTTPException(404, detail={'message': GONE})
    return rows[0]


@router.delete('/people/{person_id}', status_code=204)
async def delete_person(person_id: UUID, db: Rest = Depends(db_for)):
    """Their things are kept; they are just no longer a giver of them, nor in any group. Through delete_person() (G1
    review), which gives those things a new version under the people lock, so a page open on one of them sees the
    change rather than saving over it."""
    try:
        await db.rpc('delete_person', {'p_person_id': str(person_id)})
    except DbError as e:
        if isinstance(e.body, dict) and e.body.get('code') == 'PT404':
            raise HTTPException(404, detail={'message': GONE}) from None
        raise


@router.post('/people/{person_id}/merge')
async def merge_person(person_id: UUID, body: MergeInto, db: Rest = Depends(db_for)):
    """Everything this person gave, and their places in groups, move to `into`, then this person goes. {moved, into}."""
    moved = await merged(db.rpc('merge_people', {'p_keep': str(body.into), 'p_merged': str(person_id)}),
                         "One of the two people isn't there any more.", "A person can't be merged into themselves.")
    return {'moved': moved, 'into': str(body.into)}
