"""The app's real intake worker (app/worker.py: same claim, prompt, schema, retries and writes), with a disk cache and
a budget stop around the one OpenAI call, so a re-run of the evaluation never pays twice. Started by run.py.

Only successful answers are cached: a failed call is retried exactly as the app retries it (3 attempts at most).
"""
import argparse
import asyncio
import dataclasses
import logging
import os
from pathlib import Path

import common

import sys
sys.path.insert(0, str(common.ROOT / 'backend'))

import httpx  # noqa: E402

from app import ai as app_ai
from app.ai import AIError, OpenAIClient, strict_schema  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import service_db  # noqa: E402
from app.storage import service_storage  # noqa: E402
from app.worker import Worker, load_categories  # noqa: E402

CACHE = common.OUT / 'cache' / 'intake'
MAX_CALL_USD = 0.01   # far above a Luna card; what the budget stop reserves before each call


def cache_key(cfg, system, content, schema) -> str:
    """The edge is in the key on its own (the resized image is in `content` too), so 768 and 1,024 px cards never mix."""
    return common.call_key(cfg.model, cfg.effort, cfg.edge, cfg.max_output_tokens, system, content, strict_schema(schema))


def set_edge(edge: int) -> None:
    """Overrides MODES['single'].edge for this process only (the app's own value is untouched)."""
    app_ai.MODES['single'] = dataclasses.replace(app_ai.MODES['single'], edge=edge)


class CachingClient(OpenAIClient):
    def __init__(self, http, api_key: str, events: Path):
        super().__init__(http, api_key)
        self.events = events

    async def parse(self, cfg, system, content, schema):
        key = cache_key(cfg, system, content, schema)
        path = CACHE / f'{key}.json'
        saved = common.read_json(path)
        if saved:
            common.append(self.events, {'key': key, 'replay': True, 'usage': saved['usage']})
            return schema.model_validate(saved['answer']), saved['usage']
        common.check_budget(MAX_CALL_USD)
        try:
            out, usage = await super().parse(cfg, system, content, schema)
        except AIError as e:
            if e.usage:
                common.record('intake-failed', e.usage['cost_usd'], model=cfg.model)
            common.append(self.events, {'key': key, 'replay': False, 'error': e.reason, 'usage': e.usage})
            raise
        common.record('intake', usage['cost_usd'], model=cfg.model)
        common.write_json(path, {'answer': out.model_dump(), 'usage': usage})
        common.append(self.events, {'key': key, 'replay': False, 'usage': usage})
        return out, usage


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--fake', action='store_true')
    ap.add_argument('--edge', type=int, help="long edge in px sent to the model, instead of MODES['single'].edge")
    args = ap.parse_args()
    if args.edge:
        set_edge(args.edge)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    logging.getLogger('httpx').setLevel(logging.WARNING)
    settings = get_settings()
    if not settings.supabase_is_local:
        raise SystemExit('The evaluation worker runs against local Supabase only')
    events = Path(args.run_dir) / 'ai_events.jsonl'
    async with httpx.AsyncClient(timeout=30) as http:
        db = service_db(http)
        if args.fake:
            from app.fake_ai import FakeAIClient
            ai = FakeAIClient()
        else:
            key = settings.openai_api_key.get_secret_value()
            if not key:
                raise SystemExit('OPENAI_API_KEY is not set')
            ai = CachingClient(http, key, events)
        worker = Worker(db, service_storage(http), ai, await load_categories(db), name=f's13-eval-{os.getpid()}')
        logging.getLogger('app.worker').info('evaluation worker %s started', worker.name)
        await worker.run_forever()


if __name__ == '__main__':
    asyncio.run(main())
