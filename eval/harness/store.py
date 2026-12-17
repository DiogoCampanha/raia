"""
eval.harness.store
==================

Append-only run store and the token ledger.

Every model call is the expensive, non-reproducible step, so each run is
written once, in full, to ``runs/<experiment>.jsonl`` and never rewritten.
Scorers read these files; they never call a model. A run id is a content hash
of what defines the run, so a crashed batch resumes where it stopped and a
finished run is never paid for twice.
"""

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from .env import RUNS_DIR

_LOCK = threading.Lock()

#: USD per million tokens (input, output), from the provider's price page on the run date.
PRICES = {
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-opus-5-5": (4.0, 20.0),
    "claude-fable-5-2": (8.0, 40.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "mock": (0.0, 0.0),
    "scripted": (0.0, 0.0),
}


def sha(obj: Any) -> str:
    text = obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_id(**parts: Any) -> str:
    return sha(parts)[:24]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _path(experiment: str) -> Path:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    return RUNS_DIR / f"{experiment}.jsonl"


def load(experiment: str) -> List[Dict[str, Any]]:
    p = _path(experiment)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue  # a line cut by a crash; the run is redone
    return out


def done_ids(experiment: str, include_errors: bool = False) -> set:
    return {r["run_id"] for r in load(experiment) if include_errors or not r.get("error")}


def append(experiment: str, record: Dict[str, Any]) -> None:
    line = json.dumps(record, ensure_ascii=False, default=str)
    with _LOCK:
        with _path(experiment).open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")


def latest(experiment: str) -> Dict[str, Dict[str, Any]]:
    """The last stored result per run id (a successful retry supersedes an error)."""
    out: Dict[str, Dict[str, Any]] = {}
    for r in load(experiment):
        prev = out.get(r["run_id"])
        if prev is None or prev.get("error") or not r.get("error"):
            out[r["run_id"]] = r
    return out


# -- Token ledger ---------------------------------------------------------------


class BudgetExceeded(RuntimeError):
    pass


class Ledger:
    """Tokens and cost of every call this process makes, persisted per call."""

    def __init__(self) -> None:
        self.cap_usd: Optional[float] = None
        self._spent = None

    def cost(self, model: str, usage: Dict[str, Any]) -> float:
        pin, pout = PRICES.get(model, (0.0, 0.0))
        return (usage.get("input_tokens", 0) * pin + usage.get("output_tokens", 0) * pout) / 1e6

    def spent(self) -> float:
        # Re-read every time: several processes append to the same ledger.
        return sum(r.get("usd", 0.0) for r in load("ledger"))

    def check(self) -> None:
        if self.cap_usd is not None and self.spent() >= self.cap_usd:
            raise BudgetExceeded(f"budget cap of ${self.cap_usd:.2f} reached (spent ${self.spent():.2f})")

    def record(self, purpose: str, model: str, usage: Dict[str, Any]) -> float:
        usd = self.cost(model, usage or {})
        append("ledger", {"run_id": now(), "at": now(), "purpose": purpose, "model": model,
                          "input_tokens": (usage or {}).get("input_tokens", 0),
                          "output_tokens": (usage or {}).get("output_tokens", 0), "usd": round(usd, 6)})
        return usd


LEDGER = Ledger()


def summary(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for r in rows:
        k = f"{r.get('purpose', '?').split(':')[0]}|{r.get('model')}"
        o = out.setdefault(k, {"calls": 0, "input_tokens": 0, "output_tokens": 0, "usd": 0.0})
        o["calls"] += 1
        o["input_tokens"] += r.get("input_tokens", 0)
        o["output_tokens"] += r.get("output_tokens", 0)
        o["usd"] = round(o["usd"] + r.get("usd", 0.0), 4)
    return out
