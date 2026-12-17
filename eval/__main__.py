"""
Command line for the RAIA technical evaluation.

    python -m eval models                      # which reviewer and SUT models the key can reach
    python -m eval e4                          # guardrail fault injection (offline, no key)
    python -m eval benchmark                   # E0: generate, check, label, adjudicate, freeze
    python -m eval e1b                         # narrative-to-form fillers
    python -m eval setup                       # approve the demo cases' upstream stages once
    python -m eval run e2|e5|auditor|e6a|e6b|e6c [--workers N] [--limit N] [--split test]
    python -m eval judge e3|corpus|quality     # LLM-judged measurements
    python -m eval score                       # every metric -> runs/results.json
    python -m eval report --out DIR            # tables, figures, RESULTS.md

Common options: --budget-usd CAP stops cleanly before the cap is crossed; --mock runs the product with
its offline test double (for checking the harness, never for results).
"""

import argparse
import json
import sys


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m eval")
    ap.add_argument("command")
    ap.add_argument("what", nargs="?", default="")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--split", default=None)
    ap.add_argument("--reps", type=int, default=0)
    ap.add_argument("--model", default=None, help="RAIA's model (E6c)")
    ap.add_argument("--budget-usd", type=float, default=None)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)

    from .harness import env

    env.setup(provider="mock" if (args.mock or args.command == "e4") else "anthropic", model=args.model)
    from .harness import store

    store.LEDGER.cap_usd = args.budget_usd

    if args.command == "models":
        from .harness import llm

        for m in ["claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2", "claude-haiku-5-5"]:
            try:
                r = llm.chat(m, "Reply with one word.", "Say OK.", purpose="models:ping", max_tokens=20, cache=False)
                print(m, "OK", r["text"].strip()[:20])
            except Exception as exc:  # noqa: BLE001
                print(m, "UNAVAILABLE", f"{type(exc).__name__}: {str(exc)[:200]}")
        return

    if args.command == "e4":
        from .experiments import e4

        s = e4.run()
        print(json.dumps({k: v for k, v in s.items() if k != "cells"}, indent=1))
        for c in s["cells"]:
            print(f"  {c['fault']:<40} {c['agent']:<22} {c['detected']}/{c['n']}")
        return

    if args.command == "benchmark":
        from .benchmark import build as B
        from .experiments import real

        B.generate_all(workers=args.workers)
        B.label_all(workers=args.workers)
        real.write_payloads()
        print(B.split_and_freeze())
        return

    if args.command == "freeze":
        from .benchmark import build as B

        B.write_manifest()
        print("manifest written")
        return

    if args.command == "e1b":
        from .experiments import reviews

        _require_manifest()
        reviews.fill_forms(workers=args.workers)
        return

    if args.command == "setup":
        from .experiments import real

        print(real.setup_upstream())
        return

    if args.command == "run":
        from .experiments import real
        from .harness.runner import run_jobs

        _require_manifest()
        w = args.what
        if w == "e2":
            jobs = real.e2_jobs(args.reps or 2)
        elif w == "e5":
            jobs = real.e5_jobs_v21() if not args.split else real.e5_jobs(args.reps or 3, split=args.split)
        elif w == "auditor":
            jobs = real.auditor_jobs(args.reps or 1)
            w = "e5_auditor"
        elif w == "e6a":
            jobs = real.e6a_jobs()
        elif w == "e6b":
            jobs = real.e6b_jobs()
        elif w == "e6c":
            from raia import config

            jobs = real.e6c_jobs(args.reps or 2)
            w = f"e6c_{config.LLM_MODEL.replace('-', '_')}"
        else:
            sys.exit(f"unknown experiment {w}")
        print(run_jobs(w, jobs, workers=args.workers, limit=args.limit))
        return

    if args.command == "prepare":
        from .experiments import real

        _require_manifest()
        if args.what == "auditor":
            real.make_auditor_cases()
        elif args.what == "paraphrases":
            real.make_paraphrases(workers=args.workers)
        return

    if args.command == "judge":
        from .experiments import reviews

        {"e3": reviews.judge_citations, "corpus": reviews.audit_corpus, "quality": reviews.pairwise}[args.what](
            workers=args.workers)
        return

    if args.command == "score":
        from .scoring.score import score_all

        out = score_all()
        print(json.dumps({k: ("error" in v if isinstance(v, dict) else v) for k, v in out.items()
                          if k != "ledger"}, indent=1))
        return

    if args.command == "report":
        from .report.build import build

        print(build(args.out or None))
        return

    sys.exit(f"unknown command {args.command}")


def _require_manifest() -> None:
    from .benchmark import build as B

    bad = B.verify_manifest()
    if bad:
        sys.exit(f"benchmark files differ from the frozen manifest: {bad[:5]}")


if __name__ == "__main__":
    main()
