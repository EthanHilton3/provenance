"""Who gave a thing (G1): several givers, and groups that give. Private, so every call goes through the user's own token.

An item's givers are rows of people (item_givers), each with its own thank-you; a row may say which group it came with.
A pick is `{person}` or `{group}` (its members now) or `{group, people}` (just those, "Who was in it for this gift").
set_item_givers() in the database checks the item's version, keeps the thank-you of a person who stays, bumps the
version and saves all or none. Read back, each giver is {person, name, group, group_name, sent, sent_on, to_send}.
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


async def save_givers(db: Rest, item_id, version: int, picks: Givers) -> dict:
    """{id, version, givers}. A stale version is a 409 with the item's version now; a person, group or item that isn't
    mine (or is gone) a 404; a bad pick a 422."""
    try:
        return await db.rpc('set_item_givers', {'p_item_id': str(item_id), 'p_version': version,
                                                'p_givers': givers_arg(picks)})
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
        return HTTPException(422, detail={'message': body.get('message') or "Those givers can't be saved.",
                                          'reason': detail})
    raise e
