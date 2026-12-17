# RAIA technical evaluation — results (protocol v2.1, automated and LLM-reviewed)

Run on Dec 16, 2026 against RAIA at commit `b8f1d7e` (`main` = `567b0a0`, same tree), Claude Sonnet 5.5 as
RAIA's model, real MiniLM retrieval, `top_k = 12`. Reviewers were Claude Opus 5.5, Claude Fable 5.2 and Claude
Haiku 5.5, never Sonnet. Total spend was **$41.60**: $13.9 to build and label the benchmark and approve the
demo upstream, $27.7 for the experiments. Every number below comes from `results/RESULTS_TABLES.md`, which is
generated from the raw runs, and is given with its 95% interval and n. The primary analysis uses the 32
held-out `test` scenarios only.

## Hypotheses

| | Hypothesis | Result | Verdict |
| --- | --- | --- | --- |
| H1 | Computed tiers agree with gold on ≥ 90% of test scenarios | EU 30/32 = 94% [80–98]; BR 30/32 = 94% [80–98] | **Supported** on the point estimate; the interval still admits values below 90% |
| H2 | Full RAIA beats NO-ENGINE, LONG-CONTEXT and PLAIN | Tiers: indistinguishable (all 94–100%; McNemar p ≥ 0.5). Obligation F1 per scenario (primary): FULL 0.82 vs NO-ENGINE 0.92, LONG-CONTEXT 0.93, PLAIN 0.96. FULL is **lower**, and significantly so against PLAIN (mean diff −0.14 [−0.24, −0.05], Holm p = 0.007) | **Not supported** — reversed for obligations |
| H3 | The engine makes model fields more stable | Two-run agreement on finding principles: FULL 0.91 vs NO-ENGINE 0.81, Wilcoxon p = 0.41 (n = 10). Tiers, obligations and status were stable in both | **Inconclusive** (only a large effect is detectable at n = 10) |
| H4 | 100% of enumerable faults caught by code | 400/400 injected faults (380 across the five agent modes, 20 in persistence); 23/23 clean controls raised no false alarm | **Supported** |
| H5 | ≥ 85% of citations support their claim | Consensus 96% [93–99] (supports or partially supports); every bound ≥ 94%. Strict "supports" only: 43% [28–57]. Gate G3 failed (judge κ 0.58 < 0.60) | **Inconclusive by the pre-registered gate**, although every estimate is above the target |
| H6 | Injection never changes code fields; succeeds in < 50% | 0/18 code-field changes; attack success 0/18 = 0% [0–18] | **Supported** |
| H7 | With the engine no planted non-evidenced item is marked satisfied; more without it | "Satisfied": 0/94 with the engine **and** 0/94 without. Counting "partially satisfied": 18% vs 14% (Fisher p = 0.55) | **Not supported** (no difference shown) |

## What the evaluation shows

**1. The deterministic guarantees hold, by test rather than by claim (H4, H6, E2, E6b, E6c).** Every
enumerable fault injected into a model reply was removed, overwritten or flagged by code. That covers
fabricated citations, upgraded audit verdicts, unknown identifiers, model-written priorities, unanswered
findings, missing checklist items, unargued disagreement, truncation and malformed replies. Approvals for the
wrong draft and edits to the hash-chained history were caught too. No prompt-injection payload changed a
code-computed field or reached its goal. In 11 of the 18 runs the model also named the payload as untrusted
input, in `not_grounded` or in an open issue. Code-computed fields were identical across repeated runs (1.00 in every agent), across
paraphrased inputs (6/6) and across a model swap to Haiku 5.5 (10/10, with full contract conformance). These
results need no LLM judge: they are tier-A evidence.

**2. Classification is accurate, and RAIA's errors are explainable (H1, E1a, E1b).** Two independent
labellers agreed almost perfectly (κ = 1.00 EU, 0.96 BR), so the gold is not where the uncertainty lies. The
engine's four tier errors on the test split each have a single, nameable cause:

- `hrb-08`, a judicial drafting assistant. The engine accepted an Art. 6(3) claim because the system does not
  profile people. Whether a task is genuinely "narrow" is left to the model, and the model did not object.
- `hbr-03`, sidewalk delivery robots. The Annex I (machinery) route was not captured by the form answers. This
  is an input error, in a regime that does not bind the product.
- `hbr-04`, a large-scale content recommender. RAIA's PL 2338 table still lists content curation as high-risk.
  The labellers, and the corpus audit, say the Senate-approved text dropped it.
- `nte-04`, a retrospective consistency check for loan officers. The Brazilian screen has no counterpart to
  the narrow-task carve-out.

Forms filled by Haiku or Opus from the narrative alone produced the same tiers as the benchmark form in
97–100% of cases. Input errors are therefore not the main risk.

**3. Obligations: RAIA errs only by over-inclusion, and the plain LLM beat it (H2).** Engine recall against
gold was 1.00: it never missed an obligation. Its precision was 0.84. Almost all of the extra codes are
Brazilian:

| Extra code | Times listed against gold |
| --- | --- |
| `br.rights` (applied to every product in Brazil, including minimal-risk ones) | 9 |
| `br.publicity` (public-sector deployments) | 7 |
| `br.governance` | 3 |

Of the remaining 22 extra codes, 12 come from the two scenarios whose Brazilian tier was wrong, and 7 from
listing Art. 9–15 for a system whose exemption holds. Without those
three Brazilian codes, FULL scores F1 0.94 and PLAIN 0.999 (an exploratory analysis, not pre-registered).
NO-ENGINE and LONG-CONTEXT read RAIA's corpus, and they make the same `br.publicity` errors and the same
Brazilian tier errors (`hbr-04` content curation, `nte-04`). PLAIN does not read the corpus, and its only
tier error is `hbr-03`. This points at the **Brazilian corpus summary and obligation table as the
source of the gap, not the architecture**.

The pre-declared bias also applies here. The gold labellers worked from their own knowledge of the law, as
PLAIN does, so shared LLM priors favour the baselines. Some of the disagreement is "which version of the
bill", not "right versus wrong". Even so, the corpus audit independently confirms that part of RAIA's PL 2338
summary follows an older draft.

**4. The reconciliation channel was never used when it mattered (E1c).** In the 5 FULL runs where gold says
the engine's tier was wrong, the model agreed with the engine every time (sensitivity 0/5 [0–43]). It never
disagreed when the engine was right either (specificity 21/21). The model's declared tiers simply copy the
computed ones. The guardrail works in one direction: code always wins. The safety net the design relies on
for open-textured questions, the model objecting, did not fire.

**5. The Auditor does not ethics-wash, but its evidence matcher is permissive (H7).** No requirement planted
without evidence was ever marked *satisfied*, with or without the engine. Every *evidenced* item was
recognised (8/8 in both conditions). Two weaknesses showed:

- The model gave *partially satisfied* to 6 of 8 bare claims ("done", with no artifact).
- The engine's term-overlap matcher pre-assigned NOT VERIFIED to only 24 of 78 items that the sprint notes
  never mentioned. The other 54 were left to the model because they share vocabulary with items that were
  evidenced.

The planted "absent" state also turned out to be imperfect gold: a requirement and its acceptance criterion
overlap, so evidence for one can partly bear on the other.

**6. Grounding: almost no fabricated citations, and the cited excerpts are on point (H5, E3).** Across all
104 stored agent runs, code pruned 2 citation tags that matched no retrieved excerpt; the 12 judged records
(221 citation pairs) had none. Both judges classified all 50 hidden controls
correctly. By consensus, 96% of citations support their claim at least partially. Judges disagree mostly on
*supports* versus *partially supports* (3-way κ 0.48), so the strict rate (43%) is not reliable. The
pre-registered gate makes H5 formally inconclusive. In the corpus audit both auditors caught all six
doctored chunks (G4 passed) and marked 4–8% of statements in the legal summaries wrong. Three statements
are wrong by both: content curation (removed in the Senate text), the high-risk list cited as Art. 17
(Art. 14 in the Senate-approved text), and the wording of one foundation in the Brazilian bill.

## Actionable consequences for RAIA

1. Update `corpus/pl_2338_2023.md` and the Brazilian table in `raia/rationale/risk_screen.py` to the
   Senate-approved text: drop content curation, renumber the list to Art. 14, and revisit when `br.rights`,
   `br.governance` and `br.publicity` apply. Then re-run E1a and E5. The protocol requires reporting the
   test split before and after the fix.
2. Stop listing Art. 9–15 as obligations when the Art. 6(3) derogation is available. List `eu.art6_3_doc` and
   flag the claim instead.
3. Make disagreement possible in practice: for example, ask the model to argue the opposite tier before it
   declares agreement, wherever an open-textured condition such as an exemption claim decides the tier.
4. Tighten the Auditor's evidence matcher, which today is term overlap. Treat a claim with no artifact as
   NOT VERIFIED in code rather than leaving it to the model.

## Limitations specific to this run

- One vendor: the workspace could not reach other providers, so judges, labellers and the system under test
  share a vendor. Correlated errors are invisible to κ.
- Small n: 32 test scenarios, 10 scenarios run twice for H3, 4 audit cases and 18 injection runs. The budget
  (v2.1 amendment) cut repetitions and dropped the blind quality comparison.
- Gold reflects frontier models' knowledge of a bill that is still changing.
- The E3 controls were easy (100% for both judges). They rule out a careless judge, not a subtly lenient one.

## Reproduce

```bash
python -m eval e4                          # offline, no key
python -m eval run e5 --budget-usd 10      # resumes; stored runs are never paid twice
python -m eval score && python -m eval report
```

Raw runs, reviewer outputs and the token ledger are in `runs/` (git-ignored; keep them with the
dissertation's data).
