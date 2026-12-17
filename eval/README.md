# RAIA technical evaluation

An automated evaluation of RAIA in which every review is done by a language model other than the one under
test, checked with planted controls. `PROTOCOL.md` is the pre-registered protocol (with the v2.1 budget
amendment). `RESULTS.md` holds the findings, `results/RESULTS_TABLES.md` every number with its interval,
and `results/*.png` the figures.

## Layout

| Path | What it is |
| --- | --- |
| `benchmark/strata.py` | the 48 scenario briefs by stratum, with their design intent |
| `benchmark/build.py` | E0: generate → consistency check → blind labelling → adjudication → split → freeze |
| `scenarios/`, `gold/`, `labels/` | the frozen benchmark: inputs, gold (read by scorers only), every reviewer output |
| `auditor_cases/`, `payloads/` | planted sprint-close cases; prompt-injection payloads |
| `MANIFEST.sha256` | hashes of every frozen file; runs refuse to start if one differs |
| `harness/` | environment, real MiniLM embedding, conditions (FULL, NO_ENGINE, LONG_CONTEXT, PLAIN), runner, store, scripted faulty model |
| `experiments/` | E4 (offline), the real-model job builders, the LLM-reviewed measurements |
| `scoring/`, `report/` | every metric and statistic; tables and figures |

## Running

The API key comes from the repository's `.env`, as for the app. The MiniLM weights are read from
`RAIA_EVAL_MINILM_DIR`, `eval/.models/all-MiniLM-L6-v2`, or the local Hugging Face cache.

```bash
pip install -r requirements.txt -r requirements-dev.txt -r eval/requirements.txt
python -m eval models                      # which models the key reaches
python -m eval e4                          # guardrail fault injection: offline, no key
python -m eval benchmark                   # rebuild the benchmark (only if you want a new one)
python -m eval setup                       # approve the demo cases' upstream once
python -m eval run e5 --workers 8 --budget-usd 15
python -m eval run e2|auditor|e6a|e6b      # and: run e6c --model claude-haiku-5-5
python -m eval judge e3|corpus
python -m eval score && python -m eval report
```

Every run is stored once in `runs/` (git-ignored) under a content-hash id, so a crashed batch resumes and
nothing is paid for twice. `--budget-usd` stops cleanly before the cap.
