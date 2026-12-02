"""Side experiment, NOT the app path: is the category descriptions' share of the prompt worth it?

The same 26 photos through the app's own upload cleaning, prompt, schema and model, but with the category list as
paths only. Compares category accuracy and tokens with the real run. One sample each, so small gaps are noise.

    .venv/Scripts/python scripts/intake_eval/ablate_categories.py        (26 Luna calls, cached like the run)
"""
import asyncio
import dataclasses
import os
import sys

import common
import run
import worker_cached

import httpx

os.environ.update(run.local_env())
from app.ai import INJECTION_RULE, SINGLE_SYSTEM, AIError, propose  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import service_db  # noqa: E402
from app.images import clean_photo  # noqa: E402
from app.worker import load_categories  # noqa: E402


async def main() -> None:
    originals = sorted((common.DEFAULT_TEST_DIR / 'photos' / 'originals').glob('*.HEIC'))
    out = common.OUT / 'ablation.json'
    async with httpx.AsyncClient(timeout=30) as http:
        full = await load_categories(service_db(http))
        listing = '\n'.join(f'- {p}' for p in sorted(full.ids))
        bare = dataclasses.replace(full, system=SINGLE_SYSTEM.format(rule=INJECTION_RULE, categories=listing,
                                                                choices=full.choices))
        ai = worker_cached.CachingClient(http, get_settings().openai_api_key.get_secret_value(),
                                         common.OUT / 'ablation_events.jsonl')
        rows = common.read_json(out, {})
        for p in originals:
            try:
                card, usage = await propose(ai, 'single', clean_photo(p.read_bytes()).jpeg, bare)
            except AIError as e:
                print(f'{p.stem}: failed ({e.reason}); not retried')
                if '401' in e.reason or '429' in e.reason:
                    sys.exit(1)
                continue
            rows[p.stem] = {'category': card['category'], 'usage': usage}
            common.write_json(out, rows)
            print(f'{p.stem}: {card["category"]} ({usage["input_tokens"]} in)')
    print(f'spent so far ${common.spent():.4f}')


if __name__ == '__main__':
    asyncio.run(main())
