"""Groups of people who give together (G1), as "Aunts and Uncles". Private, so RLS does the access check.

A group gift is one row per person who was in it at the time (item_givers), so changing who is in a group changes its
gifts from then on, never the ones before. Deleting a group keeps its gifts, as gifts from each person who was in it.
Every write runs in the database (save_group(), delete_group()) under the owner's people lock, the one a merge takes.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import db_for, storage_for
from .db import DbError, Rest
from .groupings import things_with_photos
from .storage import Storage

router = APIRouter()

GONE = "That group isn't there any more."
MAX_NAME = 60
MAX_MEMBERS = 30


def _unique(people: list[UUID] | None) -> list[UUID] | None:
    if people is not None and len(set(people)) != len(people):
        raise ValueError('someone is there twice')
    return people


class GroupCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=MAX_NAME)
    members: list[UUID] = Field(min_length=1, max_length=MAX_MEMBERS)

    @model_validator(mode='after')
    def _ok(self):
        _unique(self.members)
        return self


class GroupEdit(BaseModel):
    """Its name ("Rename"), who is in it ("Change who's in it"), or both."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str | None = Field(default=None, min_length=1, max_length=MAX_NAME)
    members: list[UUID] | None = Field(default=None, min_length=1, max_length=MAX_MEMBERS)

    @model_validator(mode='after')
    def _ok(self):
        if self.name is None and self.members is None:
            raise ValueError('nothing to change')
        _unique(self.members)
        return self


async def _saved(db: Rest, group_id: UUID | None, name: str | None, members: list[UUID] | None) -> dict:
    try:
        return await db.rpc('save_group', {'p_group_id': str(group_id) if group_id else None, 'p_name': name,
                                           'p_members': [str(m) for m in members] if members is not None else None})
    except DbError as e:
        body = e.body if isinstance(e.body, dict) else {}
        code, detail = body.get('code'), body.get('details')
        if code == 'PT404' and detail == 'person':
            raise HTTPException(422, detail={'message': "Someone you picked isn't there any more. Pick again.",
                                             'reason': 'person'}) from None
        if code == 'PT404':
            raise HTTPException(404, detail={'message': GONE}) from None
        if code == 'PT422':
            raise HTTPException(422, detail={'message': body.get('message') or "That group can't be saved.",
                                             'reason': detail}) from None
        raise


@router.get('/groups')
async def list_groups(db: Rest = Depends(db_for)):
    """By name, each with `members` ([{person, name}] in order), `people`, `things` (given with the group) and
    `thanks_to_send`."""
    return await db.rpc('group_summaries', {})


@router.post('/groups', status_code=201)
async def create_group(body: GroupCreate, db: Rest = Depends(db_for)):
    """{id, name, members}."""
    return await _saved(db, None, body.name, body.members)


@router.get('/groups/{group_id}')
async def get_group(group_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    """The group (with its members and counts) and the things given with it, newest first, each with its givers."""
    rows = [g for g in await db.rpc('group_summaries', {}) if g.get('id') == str(group_id)]
    if not rows:
        raise HTTPException(404, detail={'message': GONE})
    things = await things_with_photos(db, storage, 'group_things', 'p_group_id', group_id)
    return {'group': rows[0], 'things': things}


@router.patch('/groups/{group_id}')
async def edit_group(group_id: UUID, body: GroupEdit, db: Rest = Depends(db_for)):
    """Renames it (everywhere), or changes who is in it (its gifts so far stay as they were). {id, name, members}."""
    return await _saved(db, group_id, body.name, body.members)


@router.delete('/groups/{group_id}')
async def delete_group(group_id: UUID, db: Rest = Depends(db_for)):
    """Its gifts stay, from each person who was in it. {things}: how many it had given."""
    try:
        things = await db.rpc('delete_group', {'p_group_id': str(group_id)})
    except DbError as e:
        if isinstance(e.body, dict) and e.body.get('code') == 'PT404':
            raise HTTPException(404, detail={'message': GONE}) from None
        raise
    return {'things': things}
