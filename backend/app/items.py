"""Items and categories. Every call goes through the user's own token, so Row Level Security does the access check.

R1: a create or an edit may carry `full_price`, the full price (MSRP) of the item's shared release. It is never stored
on the item: it fills the release's price through set_release_msrp() (service role) only when the release has none,
and the reply's `full_price` says whether it was set or the release kept its own. What I paid (`price_paid`), who gave
it and the occasion stay on my private item.
"""
import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from .auth import db_for, storage_for
from .db import Rest, service_db
from .photos import remove_item_photos
from .storage import Storage

logger = logging.getLogger(__name__)
router = APIRouter()

Condition = Literal['new', 'like_new', 'very_good', 'good', 'fair', 'poor']
Intent = Literal['keep', 'maybe_sell', 'sell']

# A category field's value is one plain value (text, number or yes/no), never nested. Typing the dict makes a bad
# value a 422 whose location names the field (body.attributes.<key>), so the form can show it next to that field.
# Whether a key belongs to the category is not checked: values from an old category are kept on purpose.
AttrKey = Annotated[str, Field(min_length=1, max_length=64)]
AttrValue = Annotated[str, Field(max_length=1000)] | bool | int | float
Attributes = Annotated[dict[AttrKey, AttrValue], Field(max_length=100)]


MAX_FULL_PRICE = Decimal('1000000')


def _not_ahead(d: date) -> date:
    """A thank-you's date: not before 1900 and at most a day ahead of the server's today (time zones), as the
    database's mark_thank_yous() checks."""
    if d < date(1900, 1, 1) or d > date.today() + timedelta(days=1):
        raise ValueError("that date can't be right")
    return d


SentOn = Annotated[date, AfterValidator(_not_ahead)]


class FullPrice(BaseModel):
    """The full price (MSRP) of a release: a catalog fact, shared with everyone who owns it. ISO 4217 currency.
    More than 0 and at most MAX_FULL_PRICE (R1 review): it is filled once and can't be corrected from the app, so a 0
    or a slipped digit would stick for every owner."""
    model_config = ConfigDict(extra='forbid')
    amount: Decimal = Field(gt=0, le=MAX_FULL_PRICE, max_digits=10, decimal_places=2)
    # USD only for now (Ethan, 2026-12-04): the price paid has no currency and is taken as USD. The database takes any
    # ISO 4217 code, so others can come later without a migration.
    currency: Literal['USD'] = 'USD'


class ItemCreate(BaseModel):
    """Everything a user may set. Unknown fields (owner_id, version, id...) are rejected, not ignored."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=300)
    category_id: UUID
    release_id: UUID | None = None
    parent_item_id: UUID | None = None
    occasion_id: UUID | None = None
    giver_id: UUID | None = None
    source: str | None = Field(default=None, max_length=300)
    acquired_on: date | None = None
    date_is_approximate: bool = False
    condition_grade: Condition | None = None
    sealed: bool | None = None  # null = not recorded (the AI often can't tell sealed from opened)
    intent: Intent = 'keep'
    thank_you_sent: bool = False
    # CK2: null follows the occasion's switch; true or false is this item's own choice. The date sent goes with
    # thank_you_sent (the database sets it to today when left out, and clears it when not sent).
    thank_you_needed: bool | None = None
    thank_you_sent_on: SentOn | None = None
    price_paid: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    location: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=5000)
    # On every item and searched across categories, so columns rather than category fields (attributes).
    franchise: str | None = Field(default=None, max_length=300)
    brand: str | None = Field(default=None, max_length=300)
    signed_by: str | None = Field(default=None, max_length=300)
    attributes: Attributes = Field(default_factory=dict)
    # R1: for the item's release, never stored on the item (see the module's docstring). Ignored with no release.
    full_price: FullPrice | None = None

    @model_validator(mode='after')
    def _date_with_the_tick(self):
        if self.thank_you_sent_on is not None and not self.thank_you_sent:
            raise ValueError('thank_you_sent_on goes with thank_you_sent')   # review: never dropped silently
        return self

    def row(self) -> dict:
        """The item's own columns, for the insert."""
        return self.model_dump(mode='json', exclude={'full_price'})


class ItemUpdate(BaseModel):
    """A partial edit. `version` is the version the client last read: a stale one is rejected (409).
    Only fields the client sent are changed, so an explicit null clears a nullable field."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    version: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=300)
    category_id: UUID | None = None
    release_id: UUID | None = None
    parent_item_id: UUID | None = None
    occasion_id: UUID | None = None
    giver_id: UUID | None = None
    source: str | None = Field(default=None, max_length=300)
    acquired_on: date | None = None
    date_is_approximate: bool | None = None
    condition_grade: Condition | None = None
    sealed: bool | None = None
    intent: Intent | None = None
    thank_you_sent: bool | None = None
    thank_you_needed: bool | None = None     # an explicit null: back to following the occasion
    thank_you_sent_on: SentOn | None = None
    price_paid: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    location: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=5000)
    franchise: str | None = Field(default=None, max_length=300)
    brand: str | None = Field(default=None, max_length=300)
    signed_by: str | None = Field(default=None, max_length=300)
    attributes: Attributes | None = None
    full_price: FullPrice | None = None   # R1: for the item's release, as on create

    @model_validator(mode='after')
    def _valid_edit(self):
        sent = self.model_fields_set - {'version'}
        if not sent:
            raise ValueError('nothing to update')
        for required in ('name', 'category_id', 'date_is_approximate', 'intent', 'thank_you_sent',
                         'attributes'):
            if required in sent and getattr(self, required) is None:
                raise ValueError(f'{required} cannot be null')
        if self.thank_you_sent_on is not None and 'thank_you_sent' in sent and not self.thank_you_sent:
            raise ValueError('thank_you_sent_on goes with thank_you_sent')
        return self


@router.get('/categories')
async def list_categories(db: Rest = Depends(db_for)):
    """Built-in categories plus the user's own (RLS decides which). The description says what belongs in each;
    the picker searches it."""
    return await db.select('categories', {'select': 'id,parent_id,name,owner_id,description', 'order': 'name.asc'})


@router.get('/categories/{category_id}/fields')
async def category_fields(category_id: UUID, db: Rest = Depends(db_for)):
    """The fields for a category, including those inherited from its ancestors."""
    return await db.rpc('category_fields', {'p_category_id': str(category_id)})


@router.get('/items')
async def list_items(
    category_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    before_created_at: datetime | None = None,
    before_id: UUID | None = None,
    db: Rest = Depends(db_for),
):
    """Newest first. Keyset pagination: pass the last row's created_at and id as before_created_at and before_id."""
    if (before_created_at is None) != (before_id is None):
        raise HTTPException(422, 'before_created_at and before_id go together')
    params = {'select': '*', 'order': 'created_at.desc,id.desc', 'limit': str(limit)}
    if category_id:
        params['category_id'] = f'eq.{category_id}'
    if before_created_at:
        ts = before_created_at.isoformat()
        params['or'] = f'(created_at.lt."{ts}",and(created_at.eq."{ts}",id.lt.{before_id}))'
    return await db.select('items', params)


@router.get('/items/{item_id}')
async def get_item(item_id: UUID, db: Rest = Depends(db_for)):
    """The item, with the names of its occasion and giver (`occasion`, `giver`: {name} or null) for the item page's
    "From" line (R1), and the occasion's thank-you switch (CK2: "Needs a thank-you" follows it unless the item has its
    own choice). Both are the owner's own rows (same-owner keys and RLS)."""
    rows = await db.select('items', {'select': '*,occasion:occasions(name,thank_yous),giver:people(name)',
                                     'id': f'eq.{item_id}'})
    if not rows:
        raise HTTPException(404, 'No such item')
    return rows[0]


async def fill_full_price(http, release_id: str, price: FullPrice) -> dict:
    """Gives the release its full price if it has none. {status: set | kept | failed, msrp, msrp_currency}: `kept`
    means it already had one (shown in the answer); `failed` that it could not be saved (the item is saved anyway).
    The caller has just read or written an item of the user's that links this release, through RLS."""
    try:
        out = await service_db(http).rpc('set_release_msrp', {
            'p_release_id': str(release_id), 'p_amount': str(price.amount), 'p_currency': price.currency})
        answer = {'status': 'set' if out['set'] else 'kept', 'msrp': out['msrp'], 'msrp_currency': out['msrp_currency']}
    except Exception as e:   # R1 review: the item is already saved, so never a 500 (a retry would save it twice)
        logger.warning('Could not set the full price of release %s: %r', release_id, e)
        return {'status': 'failed', 'msrp': None, 'msrp_currency': None,
                'message': "Your item is saved, but the full price couldn't be added to the shared catalog. Try again from Edit."}
    return answer


async def with_full_price(http, row: dict, price: FullPrice | None) -> dict:
    """The item row, plus `full_price` when one was sent and the item has a release."""
    if price is not None and row.get('release_id'):
        return {**row, 'full_price': await fill_full_price(http, row['release_id'], price)}
    return row


@router.post('/items', status_code=201)
async def create_item(body: ItemCreate, request: Request, db: Rest = Depends(db_for)):
    # owner_id is not sent: the column defaults to auth.uid() and the RLS policy requires it to match.
    rows = await db.insert('items', body.row())
    return await with_full_price(request.app.state.http, rows[0], body.full_price)


@router.patch('/items/{item_id}')
async def update_item(item_id: UUID, body: ItemUpdate, request: Request, db: Rest = Depends(db_for)):
    values = body.model_dump(mode='json', exclude={'version', 'full_price'}, exclude_unset=True)
    if not values:   # only a full price for the release: nothing on the item changes, so no version check
        current = await db.select('items', {'select': '*', 'id': f'eq.{item_id}'})
        if not current:
            raise HTTPException(404, 'No such item')
        return await with_full_price(request.app.state.http, current[0], body.full_price)
    if values.get('thank_you_sent_on') and 'thank_you_sent' not in values:
        # Review (CK2): a date for a thing not marked sent would be cleared by the database without a word; refuse it.
        current = await db.select('items', {'select': 'thank_you_sent', 'id': f'eq.{item_id}'})
        if not current:
            raise HTTPException(404, 'No such item')
        if not current[0]['thank_you_sent']:
            raise HTTPException(422, detail={'message': 'A thank-you date needs the thank-you marked sent.'})
    rows = await db.update('items', {'id': f'eq.{item_id}', 'version': f'eq.{body.version}'}, values)
    if rows:
        return await with_full_price(request.app.state.http, rows[0], body.full_price)
    # No row changed: either it does not exist or is not yours, or someone saved first.
    current = await db.select('items', {'select': '*', 'id': f'eq.{item_id}'})
    if not current:
        raise HTTPException(404, 'No such item')
    raise HTTPException(409, detail={'message': 'Changed since you loaded it', 'current': current[0]})


@router.delete('/items/{item_id}', status_code=204)
async def delete_item(item_id: UUID, db: Rest = Depends(db_for), storage: Storage = Depends(storage_for)):
    await remove_item_photos(db, storage, item_id)  # the database drops the photo rows with the item, not the files
    rows = await db.delete('items', {'id': f'eq.{item_id}'})
    if not rows:
        raise HTTPException(404, 'No such item')
