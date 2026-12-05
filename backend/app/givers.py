"""Who gave a thing (G1): several givers, and groups that give. Private, so every call goes through the user's own token.

An item's givers are rows of people (item_givers), each with its own thank-you; a row may say which group it came with.
A pick is `{person}` or `{group}` (its members now) or `{group, people}` (just those, "Who was in it for this gift").
set_item_givers() in the database checks the item's version, keeps the thank-you of a person who stays, bumps the
version and saves all or none; the API calls it through save_item(), with the item's own columns in the same
transaction (the G1 review). Read back, each giver is {person, name, group, group_name, sent, sent_on, to_send}.
"""
import json
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .db import DbError, Rest

MAX_PICKS = 50          # set_item_givers() holds the same caps
MAX_PEOPLE = 100


class GiverPick(BaseModel):
    """One person, or one group (all of it, or just `people`)."""
    model_config = ConfigDict(extra='forbid')
    person: UUID | None = None
    group: UUID | None = None
    people: list[UUID] | None = Field(default=None, min_length=1, max_length=MAX_PEOPLE)

    @model_validator(mode='after')
    def _one(self):
        if (self.person is None) == (self.group is None):
            raise ValueError('a giver is a person or a group')
        if self.people is not None and self.group is None:
            raise ValueError('people go with a group')
        if self.people is not None and len(set(self.people)) != len(self.people):
            raise ValueError('someone is there twice')
        return self

    def arg(self) -> dict:
        if self.person:
            return {'person': str(self.person)}
        out = {'group': str(self.group)}
        if self.people is not None:
            out['people'] = [str(p) for p in self.people]
        return out


Givers = list[GiverPick]
GIVERS_FIELD = Field(default=None, max_length=MAX_PICKS)


def givers_arg(picks: Givers) -> list[dict]:
    return [p.arg() for p in picks]


GONE_GIVER = "Someone you picked isn't there any more (a person or a group was deleted or merged). Pick again."


EMPTY_GROUP = "That group has no one in it yet. Add people to it first, or pick them one by one."
NOT_IN_GROUP = "Someone picked for a group isn't in it any more. Pick again."
PLAIN = {'empty-group': EMPTY_GROUP, 'not-in-group': NOT_IN_GROUP}


async def save_item(db: Rest, item_id, version: int | None, values: dict, picks: Givers | None) -> dict:
    """An item's own columns and its givers in one transaction (save_item() in the database, the G1 review): all or
    nothing. `item_id` None makes a new item. Returns the item's row with `givers`. A stale version is a 409 (its
    `current` is just {id, name, version}; the caller adds the rest); an item that isn't mine a 404; a person or group
    that isn't mine (or is gone) or a bad pick a 422."""
    try:
        return await db.rpc('save_item', {'p_item_id': None if item_id is None else str(item_id), 'p_version': version,
                                          'p_values': values,
                                          'p_givers': None if picks is None else givers_arg(picks)})
    except DbError as e:
        raise refusal(e) from None


def refusal(e: DbError) -> HTTPException:
    """set_item_givers()'s refusals in plain words (any other database error as it was)."""
    body = e.body if isinstance(e.body, dict) else {}
    code, detail = body.get('code'), body.get('details')
    if code == 'PT409':
        try:
            now = json.loads(detail or 'null') or {}
        except ValueError:
            now = {}
        return HTTPException(409, detail={'message': 'Changed since you loaded it', 'current': now})
    if code == 'PT404':
        if detail == 'item':
            return HTTPException(404, detail={'message': 'No such item'})
        return HTTPException(422, detail={'message': GONE_GIVER, 'reason': detail})
    if code == 'PT422':
        return HTTPException(422, detail={'message': PLAIN.get(detail) or body.get('message')
                                          or "Those givers can't be saved.", 'reason': detail})
    raise e
