"""Shared by the S13 intake evaluation scripts. Standard library only: the harness runs under the app's .venv and the
judge under the system Python that ran the feasibility test.

Everything a run writes goes under exports/s13/ (gitignored): it holds the answer key's notes, cards and costs.
"""
import hashlib
import json
import os
import threading
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'exports' / 's13'
LEDGER = OUT / 'ledger.jsonl'            # one line per paid OpenAI call, across every run
BUDGET_USD = 1.00                        # hard stop
DEFAULT_TEST_DIR = ROOT.parent / 'CS-452 Database' / '26-11-16 collection intake feasibility'
_lock = threading.Lock()


class OverBudget(SystemExit):
    """SystemExit, so the worker's catch-all `except Exception` cannot swallow it and carry on spending."""


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(line)['cost_usd'] for line in LEDGER.read_text(encoding='utf-8').splitlines() if line.strip())


def check_budget(next_call_max: float) -> None:
    total = spent()
    if total + next_call_max > BUDGET_USD:
        raise OverBudget(f'Budget stop: ${total:.4f} spent, the next call could take it past ${BUDGET_USD:.2f}')


def record(kind: str, cost_usd: float, **extra) -> None:
    append(LEDGER, {'at': datetime.now().isoformat(timespec='seconds'), 'kind': kind, 'cost_usd': cost_usd, **extra})


def append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def read_json(path: Path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def write_json(path: Path, value) -> None:
    """Atomic, so a stopped run never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding='utf-8')
    os.replace(tmp, path)


def call_key(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
