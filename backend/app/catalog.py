"""The catalog service (S12): a clean title plus kind and year hints -> ranked candidate works.

TMDB answers for films and shows, Open Library for books (by ISBN and by title). Video games stay AI and barcode only
(no IGDB yet), and every other category skips the catalog: `search()` returns status 'skipped' for them.

Order, stopping at the first step that finds a plausible title:
1. ISBN (books only), when there is one: Open Library's work for that edition.
2. The title as given, with the year hint as a filter where the catalog takes one.
3. The title loosened: bracketed text, format, platform and edition words and a year removed ("Princess Mononoke
   (1997) [Blu-ray] Steelbook" -> "Princess Mononoke"), and for a film or show the set and distributor words at the
   end, without the year filter.
4. Nothing: the card offers "none of these", which can create a user work (create_user_release()).

Box sets (F5): when a film title names a set ("The Lord of the Rings film trilogy", names_a_set()) or the AI's card
says the catalog is `tmdb_collection`, TMDB's collections are searched too (`/search/collection`, with the title cleaned
of set words, then once more with its franchise word if that finds nothing: "Pokémon Diamond and Pearl" -> "Pokémon"),
and the best two are read (`/collection/{id}`) for their films. A collection is offered first, as one choice that
links all its films (the card lets the owner untick any not in the box), next to the single films and "none of these".
Only films already out are listed (TMDB's collections carry announced ones). A search that looked for sets is always
'weak': a set is never preselected.

Ranking: title likeness first (exact, after normalizing case, punctuation and a leading "The"), then the year hint.
`strength` is 'strong' only for an exact title that the year confirms, or the only exact title when there is no year,
and never when step 3 took set words off (a set's leftover name is often one film's title too, names_a_set()).
Everything else is 'weak', and the card then preselects nothing: a weak match is never linked silently (two shows are
both called "Avatar: The Last Airbender").

Each provider call: the cache first (catalog_cache; results 30 days, empty answers 7; TMDB allows caching up to 6
months), then the shared budget (begin_catalog_call(): per user, per minute, and a pause as long as a 429 asks), then
the request with a short timeout and one retry after a short backoff on a timeout or a 5xx. A 429 or an error is never
cached. If a catalog cannot be asked, `search()` says 'unavailable' and the card still saves.

Keys and privacy: the TMDB v3 key goes only in the query string of requests to TMDB. httpx's request log (which would
print that URL) is held at WARNING, and nothing here logs a URL, a response body or an exception's text. Open Library
gets a generic User-Agent with nothing about the user. Catalog text is untrusted: cleaned, cut to length, shown as data.
"""
import asyncio
import logging
import random
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from .auth import AuthUser, current_user
from .config import Settings, get_settings
from .db import DbError, Rest, service_db
from .upc import EDITION_RE, FORMAT_RE, PLATFORM_RE, clean_text, retry_seconds

logging.getLogger('httpx').setLevel(logging.WARNING)   # its INFO line prints request URLs, TMDB's key included
logger = logging.getLogger(__name__)
router = APIRouter()

HEADERS = {'User-Agent': 'provenance-catalog/0.1', 'Accept': 'application/json'}   # generic: nothing about the user
TIMEOUT_SECONDS = 6
OL_TIMEOUT_SECONDS = 10   # Open Library answered in 5.3 s in the S12 smoke test; TMDB in well under 1 s
BACKOFF_SECONDS = 0.5
HIT_TTL = timedelta(days=30)
MISS_TTL = timedelta(days=7)
MAX_CANDIDATES = 6
MAX_SETS = 2           # collections offered (each costs one more TMDB call the first time)
MAX_PARTS = 40         # films kept from one collection
REF_RE = re.compile(r'^(tmdb_movie|tmdb_tv|tmdb_collection|ol_work):[A-Za-z0-9]{1,40}$')
FILM_REF_RE = re.compile(r'^(tmdb_movie|tmdb_tv|ol_work):[A-Za-z0-9]{1,40}$')   # a ref that is one work

Kind = Literal['movie', 'tv', 'screen', 'book', 'game', 'other']   # screen: a film or a show, not known which
Step = Literal['isbn', 'exact', 'loose', 'set', 'none']


@dataclass
class Candidate:
    ref: str                 # 'tmdb_movie:128', 'tmdb_tv:246', 'ol_work:OL27482W', 'tmdb_collection:119'
    title: str
    year: int | None
    kind: Literal['movie', 'tv', 'book', 'collection']
    source: Literal['tmdb', 'open_library']
    detail: str | None = None   # original title, or authors, or a collection's "3 films, 2001 to 2003"
    popularity: float = 0.0
    score: float = 0.0
    exact: bool = False
    parts: list[dict] | None = None   # a collection's films, in order: {ref, title, year, kind, source}


@dataclass
class Answer:
    outcome: Literal['hit', 'miss', 'rate_limited', 'error']
    items: list[dict] = field(default_factory=list)
    retry_after: float | None = None
    http_status: int | None = None


class Unavailable(Exception):
    """A catalog could not be asked (budget, rate limit, timeout, error). Nothing was cached."""


# --- titles -------------------------------------------------------------------------------------------------------

def norm_title(text: str | None) -> str:
    t = unicodedata.normalize('NFKD', text or '')
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower().replace('&', ' and ')
    t = re.sub(r'[^a-z0-9]+', ' ', t).strip()
    return re.sub(r'^the ', '', t)


YEAR_RE = re.compile(r'\(\s*((?:1[89]|20)\d\d)\s*\)')
EXTRA_WORDS_RE = re.compile(r'\b(edition|steel ?book|box ?set|digital( copy| code)?|blu-?ray|combo pack|\+)\b', re.I)


def split_year(title: str) -> tuple[str, int | None]:
    """'Princess Mononoke (1997)' -> ('Princess Mononoke', 1997): the feasibility test's model wrote search text so."""
    m = YEAR_RE.search(title or '')
    if not m:
        return (title or '').strip(), None
    return (title[:m.start()] + title[m.end():]).strip(' -:'), int(m.group(1))


# What describes the copy, not the work, when it sits at the END of a search title. work_title() writes the shared
# catalog, which has no merge tool, so it is careful: names such as "Mario Kart Wii", "Mario Kart 8 Deluxe", "Sonic
# CD", "1-2-Switch" and "(500) Days of Summer" must stay whole.
def _tail(words: str) -> re.Pattern:
    """`words` as the last thing in a title, after a space or punctuation (never a hyphen: "1-2-Switch")."""
    return re.compile(rf'(?:^|(?<=[\s,:;|/+&(\[]))(?:{words})[\s\-–—,:;|/+&.]*$', re.I)


# An "... Edition" phrase or a word that only ever names an edition; "Deluxe" or "Ultimate" alone can be the name.
EDITION_TAIL = _tail(
    r"(?:(?:\d+(?:st|nd|rd|th)[ ]anniversary|collector['’]?s|limited|special|extended|deluxe|ultimate|anniversary"
    r"|remastered|game of the year|steel ?book) )+edition|goty(?: edition)?|steel ?book|director['’]?s cut"
    r'|(?:the )?criterion collection')
# Not for games: their copy is named by its console, and "CD" can be a game's name.
FORMAT_TAIL = _tail(
    r'(?:4k(?: ultra[- ]?hd| uhd)?|ultra[- ]?hd|uhd)(?: blu[- ]?ray)?(?: disc)?|blu[- ]?ray(?: 3d)?(?: disc)?|hd[- ]dvd'
    r'|dvd|digital (?:copy|code|hd)|(?<=[+&] )digital|combo pack|vinyl|lp|cd|cassette'
    r'|hardcover|hardback|paperback|mass market paperback')
# Games only ("The Switch" is a film). Not bare "Wii", "Wii U", "Genesis" or "Saturn": game names end in them. A bare
# "Switch" only after a dash, comma or bar, or alone in brackets ("Kill Switch" is a game).
CONSOLE_TAIL = _tail(
    r'(?:(?:nintendo (?:switch(?: 2)?|3ds|ds|wii u|wii|64|game ?cube|game ?boy(?: color| advance)?|entertainment system)'
    r'|super nintendo(?: entertainment system)?|(?:sony )?(?:playstation(?: ?[1-5]| vita| portable)?|ps ?[1-5]|psp|ps ?vita)'
    r'|(?:microsoft )?xbox(?: one| 360| series [xs](?: ?[|/] ?s)?)?'
    r'|sega (?:genesis|saturn|dreamcast|cd|master system|game gear)|atari (?:2600|7800|jaguar)'
    r'|switch 2|(?:^|(?<=[-–—,|] ))switch|game ?cube|game ?boy(?: color| advance)?|gba|3ds|nes|snes|n64|dreamcast'
    r'|mega drive|master system|game gear|neo ?geo|turbografx[- ]?16)'
    r'(?: (?:video )?game)?(?: disc| card| cartridge)?|pc game)')
# Films and shows only: a game or a book can be named "... Collection" or "... Trilogy".
SET_TAIL = _tail(
    r'(?:the )?complete (?:series|collection|saga|trilogy|box ?set)'
    r'|(?:(?:the )?complete )?(?:\d+|two|three|four|five|six|seven|eight)[- ](?:film|movie)s?(?: (?:collection|set|pack))?'
    r'|(?:the )?(?:(?:motion picture|film) )?(?:trilogy|collection)|quadrilogy|double feature|box(?:ed)? ?set'
    r"|collector['’]?s set")
DISTRIBUTOR_TAIL = _tail(
    r'gkids|miramax(?: films)?|funimation|crunchyroll|lionsgate|viz media|sentai(?: filmworks)?|aniplex|shout!? factory'
    r'|warner (?:bros\.?|home video)(?: home (?:video|entertainment))?|sony pictures(?: home entertainment)?'
    r'|paramount pictures|universal studios|(?:walt )?disney home entertainment')
SCREEN_KINDS = ('movie', 'tv', 'screen')
BRACKET_RE = re.compile(r'[(\[]([^()\[\]]*)[)\]]')


def work_title(title: str | None, kind: str | None = None, *, sets: bool = True) -> str:
    """A search title without the console, format, edition, set and distributor words after the name, for the kind:
    ("The Lord of the Rings film trilogy", 'movie') -> "The Lord of the Rings". '' when nothing else is left.
    sets=False keeps the set words (names_a_set() compares the two)."""
    def unbracket(m):   # only a year, or brackets holding nothing but the words above
        inside = m.group(1).strip()
        return ' ' if re.fullmatch(r'(?:1[89]|20)\d\d', inside) or not work_title(inside, kind, sets=sets) else m.group(0)

    t = ' '.join(BRACKET_RE.sub(unbracket, title or '').split())
    patterns = [EDITION_TAIL, CONSOLE_TAIL if kind == 'game' else FORMAT_TAIL]
    if kind in SCREEN_KINDS:
        patterns += [SET_TAIL, DISTRIBUTOR_TAIL] if sets else [DISTRIBUTOR_TAIL]
    cut = True
    while cut and t:
        cut = False
        for pattern in patterns:
            m = pattern.search(t)
            if not m:
                continue
            rest = t[:m.start()].rstrip(' -–—,:;|/+&([')
            if rest.lower() in ('a', 'an', 'the') or rest.lower().endswith(' for'):   # "Smash Bros. for Nintendo 3DS"
                continue
            if rest.lower().endswith(' and') and FORMAT_TAIL.search(rest[:-4]):       # "DVD and Blu-ray"
                rest = rest[:-4]
            t, cut = rest, True
            break
    return t


def names_a_set(title: str | None, kind: str | None = None) -> bool:
    """True when a film or show title ends in set words ("The Lord of the Rings film trilogy", "... 4-Movie Collection").
    What is left once they go is often a franchise name that is also one film's title (the 1978 "The Lord of the Rings"),
    so a match on it is never strong (F3 review, EVALUATION fix 9)."""
    if kind not in SCREEN_KINDS:
        return False
    return norm_title(work_title(title, kind)) != norm_title(work_title(title, kind, sets=False))


def set_queries(title: str, kind: str | None) -> list[str]:
    """What to ask TMDB's collection search for a set's title: the title without its copy and set words, then (if
    that differs) its franchise: the part before a colon, or else, for a name of three words or more, its first word
    ("Pokémon Diamond and Pearl" -> "Pokémon"), since TMDB names a collection after the franchise ("Pokémon
    Collection"). A two-word name has no fallback: "Princess Mononoke" -> "Princess" only finds other films' sets.
    The fallback's answers count only if the collection's name is inside the title (keep_fallback())."""
    base = work_title(title, kind) or (title or '').strip()
    out = [base] if base else []
    head = re.split(r'\s*[:\-–—]\s+', base, maxsplit=1)[0] if base else ''
    if head == base:
        words = base.split()
        head = words[0] if len(words) > 2 and words[0].lower() not in ('a', 'an', 'the') and len(norm_title(words[0])) >= 3 else ''
    if head and norm_title(head) and norm_title(head) != norm_title(base):
        out.append(head)
    return out


SET_NAME_RE = re.compile(r'\s*\b(?:collection|saga|series)\s*$', re.I)
SET_STOP = {'the', 'of', 'a', 'an', 'and', 'to', 'in', 'on', 'at', 'for', 'collection', 'saga', 'series', 'film',
            'films', 'movie', 'movies', 'trilogy'}


def _content(text: str) -> set[str]:
    return set(norm_title(SET_NAME_RE.sub('', text or '')).split()) - SET_STOP


def rank_sets(cands: list['Candidate'], query: str) -> list['Candidate']:
    """Collections by how much of their name (without "Collection" and filler words) the query shares; one shared
    content word at least ("Pirates of the Caribbean Collection" shares nothing with "The Lord of the Rings"). TMDB's
    order breaks ties."""
    q = _content(query)
    for c in cands:
        n = _content(c.title)
        c.exact = bool(q) and n == q
        c.score = round(1.0 if c.exact else (len(q & n) / len(q | n) if n and q & n else 0.0), 3)
    return sorted((c for c in cands if c.score > 0), key=lambda c: -c.score)


def keep_fallback(name: str, base: str) -> bool:
    """A collection the franchise fallback found is kept only if its name (without "Collection") is inside the set's
    title, as whole words: "Pokémon Collection" for "Pokémon Diamond and Pearl", never "The Princess Diaries
    Collection" for "Princess Mononoke"."""
    n = norm_title(SET_NAME_RE.sub('', name or ''))
    return bool(n) and f' {n} ' in f' {norm_title(base)} '


# For a film-or-show ('screen') title, collections are searched only when its set words are about films: TMDB's
# collections are films only, and "The Complete Series" is a show ("Avatar: The Last Airbender The Complete Series"
# must not be offered James Cameron's Avatar Collection).
FILM_SET_RE = re.compile(r'\b(?:trilogy|quadrilogy|double feature|motion picture|(?:\d+|two|three|four|five|six|seven|eight)'
                         r'[- ](?:film|movie)s?|(?:film|movie) (?:collection|set|pack))\b', re.I)
SERIES_RE = re.compile(r'\b(?:series|seasons?|episodes?|volumes?|vol\.?)\b', re.I)


def wants_sets(title: str, kind: str | None, hint: bool = False) -> bool:
    """Whether to search TMDB's collections for this title."""
    if kind == 'movie':
        return hint or names_a_set(title, kind)
    if kind == 'screen':
        return bool(FILM_SET_RE.search(title or '')) and not SERIES_RE.search(title or '') and names_a_set(title, kind)
    return False


def set_without_work(title: str | None, kind: str | None) -> bool:
    """F7: a new work's title that names a box of films, so "None of these" makes no work for it. As wants_sets(),
    except that a title with series or season words is judged as a film-or-show: the card files a film-or-show as a
    film ('screen' -> 'movie'), and "Breaking Bad Complete Series Box Set" is a show, whose work is "Breaking Bad"."""
    t = title or ''
    return wants_sets(t, 'screen' if kind == 'movie' and SERIES_RE.search(t) else kind)


def loosen(title: str, kind: str | None = None) -> str:
    """The looser search title (never written anywhere): bracketed text and format, platform and edition words removed
    wherever they are, after work_title() has taken set and distributor words off a film or show's end."""
    if kind in SCREEN_KINDS:
        title = work_title(title, kind)
    t = re.sub(r'[(\[][^()\[\]]*[)\]]', ' ', title or '')
    for pattern in (FORMAT_RE, PLATFORM_RE, EDITION_RE, EXTRA_WORDS_RE):
        t = pattern.sub(' ', t)
    t = re.sub(r'\s+', ' ', t)
    return t.strip(' -:/,')


def _year(date: str | None) -> int | None:
    m = re.match(r'^\s*(\d{4})', date or '')
    return int(m.group(1)) if m else None


def rank(cands: list[Candidate], query: str, year: int | None) -> list[Candidate]:
    q = norm_title(query)
    qwords = set(q.split())
    for c in cands:
        names = [norm_title(c.title)] + ([norm_title(c.detail)] if c.source == 'tmdb' and c.detail else [])
        c.exact = q in names
        likeness = 1.0 if c.exact else max(
            (len(qwords & set(n.split())) / len(qwords | set(n.split())) if n else 0.0) for n in names)
        fit = 0.5 if year is None or c.year is None else 1.0 if c.year == year else 0.6 if abs(c.year - year) == 1 else 0.0
        c.score = round(0.7 * likeness + 0.3 * fit, 3)
    return sorted(cands, key=lambda c: (-c.score, -c.popularity))


def strength(cands: list[Candidate], year: int | None) -> Literal['strong', 'weak'] | None:
    if not cands:
        return None
    top = cands[0]
    exact = [c for c in cands if c.exact]
    if top.exact and year is not None and top.year == year and sum(1 for c in exact if c.year == year) == 1:
        return 'strong'
    if top.exact and year is None and len(exact) == 1:
        return 'strong'
    return 'weak'


def plausible(cands: list[Candidate]) -> bool:
    return any(c.score >= 0.5 for c in cands)


# --- providers ------------------------------------------------------------------------------------------------------

async def get_json(http: httpx.AsyncClient, url: str, params: dict, *, retries: int = 1,
                   backoff: float | None = None, timeout: float = TIMEOUT_SECONDS) -> tuple[int | None, dict | None, httpx.Headers | None]:
    """(status, body, headers); status None when no answer came. One retry after a timeout, network error or 5xx."""
    backoff = BACKOFF_SECONDS if backoff is None else backoff
    for attempt in range(retries + 1):
        try:
            resp = await http.get(url, params=params, headers=HEADERS, timeout=timeout)
        except httpx.HTTPError as e:
            status, body, headers, why = None, None, None, type(e).__name__
        else:
            try:
                body = resp.json()
            except ValueError:
                body = None
            status, headers, why = resp.status_code, resp.headers, f'HTTP {resp.status_code}'
            if status < 500:
                return status, body, headers
        if attempt < retries:
            logger.info('catalog request failed (%s); retrying', why)
            await asyncio.sleep(backoff * (2 ** attempt) * (1 + random.random() / 2))
    return status, body, headers


def answer_of(status: int | None, body, headers, items_of) -> Answer:
    if status == 429:
        return Answer('rate_limited', retry_after=retry_seconds(headers or httpx.Headers()), http_status=429)
    if status == 404:
        return Answer('miss', http_status=404)
    if status != 200 or not isinstance(body, dict):
        return Answer('error', http_status=status)
    items = items_of(body)
    return Answer('hit' if items else 'miss', items, http_status=200)


def _tmdb_item(kind: str, r: dict) -> dict | None:
    if not isinstance(r, dict) or not isinstance(r.get('id'), int):
        return None
    title = clean_text(r.get('title') if kind == 'movie' else r.get('name'), 300)
    if not title:
        return None
    original = clean_text(r.get('original_title') if kind == 'movie' else r.get('original_name'), 300)
    return {'ref': f'tmdb_{kind}:{r["id"]}', 'title': title, 'kind': kind, 'source': 'tmdb',
            'year': _year(r.get('release_date') if kind == 'movie' else r.get('first_air_date')),
            'detail': original if original and original != title else None,
            'popularity': float(r.get('popularity') or 0)}


def _collection_item(r: dict) -> dict | None:
    """A /search/collection result: no films yet (those come from /collection/{id})."""
    if not isinstance(r, dict) or not isinstance(r.get('id'), int):
        return None
    name = clean_text(r.get('name'), 300)
    if not name:
        return None
    original = clean_text(r.get('original_name'), 300)
    return {'ref': f'tmdb_collection:{r["id"]}', 'title': name, 'kind': 'collection', 'source': 'tmdb', 'year': None,
            'detail': original if original and original != name else None, 'popularity': 0.0}


def _collection_full(body: dict, today: str | None = None) -> dict | None:
    """A /collection/{id} answer: the collection and its films that are out, oldest first. None if none are."""
    item = _collection_item(body)
    if not item:
        return None
    today = today or datetime.now(timezone.utc).date().isoformat()
    films = []
    for p in body.get('parts') or []:
        film = _tmdb_item('movie', p) if isinstance(p, dict) and p.get('media_type', 'movie') == 'movie' else None
        date = (p.get('release_date') or '') if film else ''
        if film and re.match(r'^\d{4}-\d{2}-\d{2}$', date) and date <= today:   # announced films are not in a box yet
            films.append((date, film))
    films.sort(key=lambda d: (d[0], d[1]['title']))
    parts = [f for _, f in films][:MAX_PARTS]
    if not parts:
        return None
    years = [f['year'] for f in parts if f['year']]
    span = f', {years[0]} to {years[-1]}' if years and years[0] != years[-1] else f', {years[0]}' if years else ''
    return {**item, 'detail': f'{len(parts)} film{"s" if len(parts) != 1 else ""}{span}', 'parts': parts}


def _ol_item(doc: dict) -> dict | None:
    key = (doc or {}).get('key') or ''
    m = re.fullmatch(r'/works/(OL[0-9]+W)', key)
    title = clean_text(doc.get('title'), 300)
    if not m or not title:
        return None
    authors = [a for a in (clean_text(x, 100) for x in (doc.get('author_name') or [])[:3]) if a]
    year = doc.get('first_publish_year') if isinstance(doc.get('first_publish_year'), int) else _year(doc.get('first_publish_date'))
    return {'ref': f'ol_work:{m.group(1)}', 'title': title, 'kind': 'book', 'source': 'open_library', 'year': year,
            'detail': ', '.join(authors) or None, 'popularity': float(doc.get('edition_count') or 0)}


class Tmdb:
    def __init__(self, http: httpx.AsyncClient, api_key: str, base: str):
        self.http, self._key, self.base = http, api_key, base.rstrip('/')

    async def search(self, kind: str, query: str, year: int | None) -> Answer:
        params = {'api_key': self._key, 'query': query, 'include_adult': 'false', 'language': 'en-US'}
        if year:
            params['year' if kind == 'movie' else 'first_air_date_year'] = str(year)
        st, body, h = await get_json(self.http, f'{self.base}/search/{kind}', params)
        return answer_of(st, body, h, lambda b: [i for i in (_tmdb_item(kind, r) for r in (b.get('results') or [])[:10]) if i])

    async def search_collection(self, query: str) -> Answer:
        params = {'api_key': self._key, 'query': query, 'include_adult': 'false', 'language': 'en-US'}
        st, body, h = await get_json(self.http, f'{self.base}/search/collection', params)
        return answer_of(st, body, h, lambda b: [i for i in (_collection_item(r) for r in (b.get('results') or [])[:10]) if i])

    async def collection(self, tmdb_id: str) -> Answer:
        st, body, h = await get_json(self.http, f'{self.base}/collection/{tmdb_id}', {'api_key': self._key, 'language': 'en-US'})
        return answer_of(st, body, h, lambda b: [i for i in [_collection_full(b)] if i])

    async def details(self, kind: str, tmdb_id: str) -> Answer:
        st, body, h = await get_json(self.http, f'{self.base}/{kind}/{tmdb_id}', {'api_key': self._key, 'language': 'en-US'})
        return answer_of(st, body, h, lambda b: [i for i in [_tmdb_item(kind, b)] if i])


class OpenLibrary:
    FIELDS = 'key,title,author_name,first_publish_year,edition_count'

    def __init__(self, http: httpx.AsyncClient, base: str):
        self.http, self.base = http, base.rstrip('/')

    async def by_isbn(self, isbn: str) -> Answer:
        st, body, h = await get_json(self.http, f'{self.base}/search.json', {'q': f'isbn:{isbn}', 'fields': self.FIELDS, 'limit': '3'},
                                     timeout=OL_TIMEOUT_SECONDS)
        return answer_of(st, body, h, lambda b: [i for i in (_ol_item(d) for d in (b.get('docs') or [])) if i])

    async def search(self, title: str) -> Answer:
        st, body, h = await get_json(self.http, f'{self.base}/search.json', {'title': title, 'fields': self.FIELDS, 'limit': '8'},
                                     timeout=OL_TIMEOUT_SECONDS)
        return answer_of(st, body, h, lambda b: [i for i in (_ol_item(d) for d in (b.get('docs') or [])) if i])

    async def work(self, key: str) -> Answer:
        st, body, h = await get_json(self.http, f'{self.base}/works/{key}.json', {}, timeout=OL_TIMEOUT_SECONDS)
        return answer_of(st, body, h, lambda b: [i for i in [_ol_item({**b, 'key': f'/works/{key}'})] if i])


# --- the service ----------------------------------------------------------------------------------------------------

class Catalog:
    def __init__(self, svc: Rest, http: httpx.AsyncClient, settings: Settings, user_id: str):
        self.svc, self.settings, self.user_id = svc, settings, user_id
        self.tmdb = Tmdb(http, settings.tmdb_api_key.get_secret_value(), settings.tmdb_url)
        self.ol = OpenLibrary(http, settings.openlibrary_url)

    async def _cached(self, key: str) -> dict | None:
        now = datetime.now(timezone.utc).isoformat()
        rows = await self.svc.select('catalog_cache', {'select': 'response', 'key': f'eq.{key}', 'expires_at': f'gt.{now}'})
        return rows[0]['response'] if rows else None

    async def _store(self, key: str, value: dict, ttl: timedelta) -> None:
        now = datetime.now(timezone.utc)
        try:
            await self.svc.upsert('catalog_cache', {'key': key, 'response': value, 'fetched_at': now.isoformat(),
                                                    'expires_at': (now + ttl).isoformat()}, on_conflict='key')
        except DbError as e:   # the answer still stands; the next search just asks again
            logger.error('Could not cache %s: %s', key.split(':')[0], e.status)

    async def _ask(self, provider: str, key: str, call) -> list[dict]:
        """Cache, budget, call, record, cache. Raises Unavailable; never caches a 429 or an error."""
        cached = await self._cached(key)
        if cached is not None:
            return cached.get('items') or []
        s = self.settings
        limits = {'tmdb': (s.tmdb_daily_budget, s.tmdb_per_user_daily, s.tmdb_per_minute),
                  'openlibrary': (s.openlibrary_daily_budget, s.openlibrary_per_user_daily, s.openlibrary_per_minute)}[provider]
        try:
            call_id = await self.svc.rpc('begin_catalog_call', {'p_provider': provider, 'p_user': self.user_id,
                                                                'p_daily': limits[0], 'p_per_user': limits[1], 'p_per_minute': limits[2]})
        except DbError as e:
            info = e.body if isinstance(e.body, dict) else {}
            if info.get('code') in ('PT429', 'PT503'):
                raise Unavailable(info.get('message') or 'The catalog is busy') from None
            raise
        ans: Answer = await call()
        values = {'http_status': ans.http_status, 'outcome': ans.outcome, 'retry_after': None}
        if ans.outcome == 'rate_limited':
            values['retry_after'] = (datetime.now(timezone.utc) + timedelta(seconds=ans.retry_after or 60)).isoformat()
            logger.warning('%s rate limited us for %.0f s', provider, ans.retry_after or 60)
        elif ans.outcome == 'error':
            logger.warning('%s did not answer (HTTP %s)', provider, ans.http_status)
        try:
            await self.svc.update('catalog_calls', {'id': f'eq.{call_id}'}, values)
        except DbError as e:
            logger.error('Could not record catalog call %s: %s', call_id, e.status)
        if ans.outcome in ('rate_limited', 'error'):
            raise Unavailable('The catalog is busy' if ans.outcome == 'rate_limited' else "The catalog didn't answer")
        await self._store(key, {'items': ans.items}, HIT_TTL if ans.items else MISS_TTL)
        for item in ans.items:   # each candidate by its ref, so linking reads the catalog's facts, not the client's
            if item.get('kind') == 'collection' and not item.get('parts'):
                continue         # a search result: its films come with /collection/{id}, stored then
            await self._store(f'work:{item["ref"]}', item, HIT_TTL)
            for part in item.get('parts') or []:   # a collection's films, so a set's save reads them from here
                await self._store(f'work:{part["ref"]}', part, HIT_TTL)
        return ans.items

    async def _step(self, kinds: list[str], title: str, year: int | None) -> tuple[list[Candidate], int]:
        """Candidates from every catalog for these kinds, and how many of those catalogs could not be asked."""
        q = title.lower()[:200]
        out, failed = [], 0
        for kind in kinds:
            try:
                if kind == 'book':
                    items = await self._ask('openlibrary', f'ol:search:{q}', lambda: self.ol.search(title))
                else:
                    items = await self._ask('tmdb', f'tmdb:{kind}:search:{q}:{year or ""}',
                                            lambda k=kind: self.tmdb.search(k, title, year))
            except Unavailable:
                failed += 1
                continue
            out += [Candidate(**i) for i in items]
        return out, failed

    async def _sets(self, title: str, kind: str) -> tuple[list[Candidate], int]:
        """Up to MAX_SETS collections with their films, and how many TMDB calls could not be made."""
        found, failed = [], 0
        queries = set_queries(title, kind)
        for n, query in enumerate(queries):
            q = query.lower()[:200]
            try:
                items = await self._ask('tmdb', f'tmdb:collection:search:{q}', lambda qq=query: self.tmdb.search_collection(qq))
            except Unavailable:
                return [], failed + 1
            cands = [Candidate(**i) for i in items]
            if n:   # the franchise fallback: only collections named inside the title, scored against the whole title
                cands = [c for c in cands if keep_fallback(c.title, queries[0])]
            found = rank_sets(cands, queries[0] if n else query)
            if found:
                break
        out = []
        for c in found[:MAX_SETS]:
            ident = c.ref.split(':', 1)[1]
            try:
                full = await self._ask('tmdb', f'tmdb:collection:{ident}', lambda i=ident: self.tmdb.collection(i))
            except Unavailable:
                failed += 1
                continue
            if full:
                out.append(Candidate(**{**full[0], 'score': c.score, 'exact': c.exact}))
        return out, failed

    async def search(self, title: str, kind: Kind | None, year: int | None = None, isbn: str | None = None,
                     collection: bool = False) -> dict:
        found = await self._search(title, kind, year, isbn)
        clean = split_year(clean_text(title, 300) or '')[0]
        if not clean or not wants_sets(clean, kind, collection):
            return found
        sets, failed = await self._sets(clean, kind)
        films = [Candidate(**{k: v for k, v in c.items()}) for c in found['candidates']]
        if not sets and failed and not films:
            out = found if found['status'] == 'unavailable' else result('unavailable', 'none', [], None)
        elif not sets and not films:
            out = found
        else:   # looked like a set: never preselect, whether the answer is a collection or one of the films
            out = result('ok', found['step'] if films else 'set', sets + films, 'weak')
        # F7: the card knows it is a box set, so "None of these" lists the box's films and shares no work.
        return {**out, 'sets': True}

    async def _search(self, title: str, kind: Kind | None, year: int | None = None, isbn: str | None = None) -> dict:
        if kind not in ('movie', 'tv', 'screen', 'book'):
            return result('skipped', 'none', [], None)
        title, year_in_title = split_year(clean_text(title, 300) or '')
        year = year or year_in_title
        kinds = ['book'] if kind == 'book' else ['movie', 'tv'] if kind == 'screen' else [kind]
        unavailable = 0
        if kind == 'book' and isbn:
            try:
                items = await self._ask('openlibrary', f'ol:isbn:{isbn}', lambda: self.ol.by_isbn(isbn))
            except Unavailable:
                unavailable += 1
            else:
                if items:   # the ISBN names the edition: its work is the answer
                    cands = [Candidate(**i, score=1.0, exact=True) for i in items]
                    return result('ok', 'isbn', cands, 'strong' if len(cands) == 1 else 'weak')
        if not title:
            return result('unavailable' if unavailable else 'ok', 'none', [], None)

        steps = [('exact', title, year)]
        loose = loosen(title, kind)
        if loose and norm_title(loose) != norm_title(title):
            steps.append(('loose', loose, None))
        elif year:
            steps.append(('loose', title, None))
        seen = None   # the first unlikely answer: shown as weak choices if no step does better
        for step, query, y in steps:
            cands, failed = await self._step(kinds, query, y)
            unavailable += failed
            cands = rank(cands, query, year)
            if plausible(cands):
                # A set's loosened title is the franchise name: an exact match on it is one film, not the set.
                strong = 'weak' if step == 'loose' and names_a_set(title, kind) else strength(cands, year)
                return result('ok', step, cands, strong)
            seen = seen or (cands and (step, cands))
            if failed == len(kinds):   # nobody answered: a looser query won't help
                break
        if seen:
            return result('ok', seen[0], seen[1], 'weak')
        return result('unavailable' if unavailable else 'ok', 'none', [], None)

    async def collections(self, query: str) -> list[Candidate]:
        """TMDB collections sharing a content word with the query, best first (New set's find, S15a). Their films
        are not read here: work(ref) reads one collection's (cached). Raises Unavailable."""
        q = query.lower()[:200]
        items = await self._ask('tmdb', f'tmdb:collection:search:{q}', lambda: self.tmdb.search_collection(query))
        return rank_sets([Candidate(**i) for i in items], query)

    async def work(self, ref: str) -> dict:
        """A candidate's catalog facts by its ref: the cache, else the catalog. Raises Unavailable or LookupError.
        A collection's facts list its films (`parts`), each with its own ref, title and year."""
        if not REF_RE.match(ref):
            raise LookupError('Not a catalog reference')
        cached = await self._cached(f'work:{ref}')
        if cached:
            return cached
        source, ident = ref.split(':', 1)
        if source == 'ol_work':
            items = await self._ask('openlibrary', f'work:{ref}:fetch', lambda: self.ol.work(ident))
        elif source == 'tmdb_collection':
            items = await self._ask('tmdb', f'work:{ref}:fetch', lambda: self.tmdb.collection(ident))
        else:
            kind = source.removeprefix('tmdb_')
            items = await self._ask('tmdb', f'work:{ref}:fetch', lambda: self.tmdb.details(kind, ident))
        if not items:
            raise LookupError('That catalog entry no longer exists')
        return items[0]


def result(status: str, step: Step, cands: list[Candidate], strong: str | None) -> dict:
    cands = ([c for c in cands if c.kind == 'collection'][:MAX_SETS]
             + [c for c in cands if c.kind != 'collection'][:MAX_CANDIDATES])
    return {'status': status, 'step': step, 'strength': strong, 'sets': False,
            'candidates': [{k: v for k, v in asdict(c).items() if k != 'popularity' and not (k == 'parts' and v is None)}
                           for c in cands],
            'sources': sorted({c.source for c in cands}),
            'message': "The catalog can't be reached right now; you can still save" if status == 'unavailable' else None}


def catalog_for(request: Request, user: AuthUser = Depends(current_user)) -> Catalog:
    http = request.app.state.http
    return Catalog(service_db(http), http, get_settings(), user.id)


class Search(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(default='', max_length=300)
    kind: Kind | None = None
    year: int | None = Field(default=None, ge=1000, le=3000)
    isbn: str | None = Field(default=None, pattern=r'^97[89][0-9]{10}$')
    collection: bool = False    # the AI's card says it is a set (catalog tmdb_collection): look for TMDB collections too


@router.post('/catalog/search')
async def search(body: Search, catalog: Catalog = Depends(catalog_for)):
    """status: ok (with candidates, maybe none), skipped (this kind has no catalog), unavailable (can't ask now).
    strength: strong (preselect it) or weak (show, preselect nothing). step: which fallback answered ('set': only
    collections). A candidate of kind 'collection' is a box set: `parts` lists its films, and picking it links them all.
    sets: the title looked like a box set, so TMDB's collections were searched too (F7: the card then never makes a
    new work for it)."""
    return await catalog.search(body.title, body.kind, body.year, body.isbn, body.collection)
