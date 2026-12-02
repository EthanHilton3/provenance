"""The app's real API (app.main:app) with INFO logging, so the embedding cost lines reach the run log. Started by
run.py."""
import argparse
import logging
import sys

import common

sys.path.insert(0, str(common.ROOT / 'backend'))

import uvicorn  # noqa: E402

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, required=True)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    logging.getLogger('httpx').setLevel(logging.WARNING)
    from app.config import get_settings
    if not get_settings().supabase_is_local:
        raise SystemExit('The evaluation API runs against local Supabase only')
    uvicorn.run('app.main:app', host='127.0.0.1', port=args.port, log_level='warning')
