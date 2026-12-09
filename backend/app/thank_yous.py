"""Thank-yous marked sent, or undone, one or several at once (CK2). Private, so it goes through the user's own token.

G1: a thank-you is one giver's, so each is (item, person), with the item's version. One call, the ids in the body:
mark_thank_yous() in the database checks each thing's version and saves all or none. A stale version on any is a 409
that names them ("“Quilt” and “Mixer” were changed..."); a thank-you that isn't mine or is gone (the person was taken
off the gift) is a 404. Marking sent takes a date (today unless changed, from the user's own calendar); undoing clears
it. Each thing's version moves once.
"""
import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .auth import db_for
from .db import DbError, Rest
from .items import SentOn

router = APIRouter()

MAX_AT_ONCE = 500


class ThankYou(BaseModel):
    """One giver's thank-you for one thing, and the version of the thing this page read."""
    model_config = ConfigDict(extra='forbid')
    item: UUID
    person: UUID
    version: int = Field(ge=1)


class MarkThankYous(BaseModel):
    """`sent` true marks them sent on `sent_on`; false undoes it (no date)."""
    model_config = ConfigDict(extra='forbid')
    rows: list[ThankYou] = Field(min_length=1, max_length=MAX_AT_ONCE)
    sent: bool
    sent_on: SentOn | None = None

    @model_validator(mode='after')
    def _valid(self):
        if len({(r.item, r.person) for r in self.rows}) != len(self.rows):
            raise ValueError('each thank-you once')
        versions = {}
        for r in self.rows:
            if versions.setdefault(r.item, r.version) != r.version:
                raise ValueError('one thing with two versions')
        if self.sent and self.sent_on is None:
            raise ValueError('sent_on is needed to mark them sent')
        if not self.sent and self.sent_on is not None:
            raise ValueError('undoing takes no date')
        return self


def names(rows: list[dict]) -> str:
    """“Quilt”, “Quilt” and “Mixer”, or “Quilt”, “Mixer” and 2 more."""
    quoted = [f'“{r.get("name") or "A thing"}”' for r in rows]
    if not quoted:
        return 'Some of these'
    if len(quoted) > 3:
        return f'{", ".join(quoted[:2])} and {len(quoted) - 2} more'
    return quoted[0] if len(quoted) == 1 else f'{", ".join(quoted[:-1])} and {quoted[-1]}'


def _detail(body: dict):
    """The JSON list the database put in the error's detail."""
    try:
        return json.loads(body.get('details') or 'null')
    except ValueError:
        return None


@router.post('/thank-yous')
async def mark_thank_yous(body: MarkThankYous, db: Rest = Depends(db_for)):
    """{rows: [{item, person, version, sent, sent_on}]}, every one saved, or none. `version` is the thing's new one."""
    args = {'p_rows': [{'item': str(r.item), 'person': str(r.person), 'version': r.version} for r in body.rows],
            'p_sent': body.sent,
            'p_on': body.sent_on.isoformat() if body.sent_on else None}
    try:
        out = await db.rpc('mark_thank_yous', args)
    except DbError as e:
        err = e.body if isinstance(e.body, dict) else {}
        if err.get('code') == 'PT409':
            stale = _detail(err) or []
            one = len(stale) == 1
            raise HTTPException(409, detail={
                'message': f'{names(stale)} {"was" if one else "were"} changed somewhere else since this page opened, '
                           'so nothing was saved. ' + ('It shows as it is now: try again if it still needs it.' if one else
                                                       'They show as they are now: try again if they still need it.'),
                'conflicts': [{'id': r.get('id'), 'name': r.get('name')} for r in stale]}) from None
        if err.get('code') == 'PT404':
            gone = _detail(err) or []
            many = len(gone) > 1
            raise HTTPException(404, detail={
                'message': f'{len(gone) if many else "One"} of these {"aren" if many else "isn"}\'t there any more, '
                           'so nothing was saved.' if gone else "These aren't there any more, so nothing was saved.",
                'missing': gone}) from None
        if err.get('code') == 'PT422':
            raise HTTPException(422, detail={'message': err.get('message') or "That can't be saved.",
                                             'reason': err.get('details')}) from None
        raise
    return {'rows': out or []}

