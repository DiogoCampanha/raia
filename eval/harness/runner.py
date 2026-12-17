"""
eval.harness.runner
===================

Executes a list of jobs: resumable, interleaved, parallel, budget-capped.

Jobs of every condition are shuffled together with a fixed seed before they
run, so any drift in the provider's model over the session hits all conditions
alike. A job whose run id is already stored without error is skipped.
"""

import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List

from . import store
from .conditions import execute


def job_id(job: Dict[str, Any]) -> str:
    from raia import config

    return store.run_id(experiment=job["experiment"], condition=job["condition"], agent=job["agent"],
                        case=job["case"], inputs_sha=job.get("inputs_sha"), model=config.LLM_MODEL,
                        rep=job["rep"], variant=job.get("variant", ""))


def run_jobs(experiment: str, jobs: List[Dict[str, Any]], workers: int = 6, seed: int = 7,
             limit: int = 0) -> Dict[str, int]:
    for j in jobs:
        j["experiment"] = experiment
        j["inputs_sha"] = j.get("inputs_sha") or store.sha(j["inputs"])
        j["run_id"] = job_id(j)
    done = store.done_ids(experiment)
    todo = [j for j in jobs if j["run_id"] not in done]
    random.Random(seed).shuffle(todo)
    if limit:
        todo = todo[:limit]
    stats = {"total": len(jobs), "skipped": len(jobs) - len(todo), "ok": 0, "error": 0, "stopped": 0}
    print(f"[{experiment}] {len(todo)} job(s) to run, {stats['skipped']} already stored; "
          f"spent so far ${store.LEDGER.spent():.2f}", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(execute, j): j for j in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            res = fut.result()
            res["started_at"] = store.now()
            if res.get("error") and "BudgetExceeded" in res["error"]:
                stats["stopped"] += 1
                continue
            store.append(experiment, res)
            stats["error" if res.get("error") else "ok"] += 1
            if i % 5 == 0 or i == len(todo):
                print(f"[{experiment}] {i}/{len(todo)} done ({stats['error']} errors) "
                      f"${store.LEDGER.spent():.2f} {time.time() - t0:.0f}s", flush=True)
            if res.get("error"):
                print(f"   error {res['condition']} {res['case']} rep{res['rep']}: {res['error'][:200]}",
                      file=sys.stderr, flush=True)
    return stats
