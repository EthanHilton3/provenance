"""What an occasion's, a person's and (G1) a group's page share (S14b): their things with signed main photos, the plain
words for the database's refusals, and the rename and merge bodies.

Everything goes through the user's own token, so RLS keeps it to the owner's rows. Merging runs in the database
(merge_occasions(), merge_people()): one transaction, both rows locked, another owner's row "not there".
"""
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .collections import _sign
from .photos import look_fields, photo_looks
from .db import DbError, Rest
from .storage import Storage

MAX_NAME = 120
# G1: `givers` is each thing's givers in order, [{person, name, group, group_name, sent, sent_on, to_send}];
# `needs_thank_you` whether the thing wants thank-yous at all (each giver's `to_send` says whose is still to send).
THING_COLUMNS = ('name', 'category_id', 'release_id', 'created_at', 'version', 'occasion_id', 'occasion_name',
                 'occasion_kind', 'thank_you_needed', 'needs_thank_you', 'givers')


class Rename(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=MAX_NAME)


class MergeInto(BaseModel):
    """The one kept: everything of the one in the URL moves to it, and the one in the URL goes."""
    model_config = ConfigDict(extra='forbid')
    into: UUID


async def things_with_photos(db: Rest, storage: Storage, function: str, arg: str, row_id: UUID) -> list[dict]:
    """The page's things, newest first, each with a signed main photo URL (never a storage path)."""
    rows = await db.rpc(function, {arg: str(row_id)})
    urls = await _sign(storage, [r['storage_path'] for r in rows if r.get('storage_path')])
    # U3: each photo as it was turned; V4a: its cutout and framing, when it has them.
    looks = await photo_looks(db, storage, [r.get('storage_path') for r in rows])
    return [{'id': r['item_id'], **{k: r.get(k) for k in THING_COLUMNS},
             'photo_url': urls.get(r['storage_path']) if r.get('storage_path') else None,
             'photo_turn': (looks.get(r.get('storage_path')) or {}).get('turn', 0),
             **look_fields(looks.get(r.get('storage_path')))} for r in rows]


async def merged(call, gone: str, same: str):
    """Runs a merge, turning its refusals into plain words."""
    try:
        return await call
    except DbError as e:
        body = e.body if isinstance(e.body, dict) else {}
        if body.get('code') == 'PT422':
            raise HTTPException(422, detail={'message': same, 'reason': body.get('details')}) from None
        if body.get('code') == 'PT404':
            raise HTTPException(404, detail={'message': gone}) from None
        raise
