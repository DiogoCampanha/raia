# RAIA technical evaluation protocol — automated, LLM-reviewed (v2)

Dec 16, 2026 · supersedes the v1 protocol of the same date

## Summary

The evaluation answers one question: **are RAIA's outputs correct, consistent and grounded, and do its
deterministic mechanisms make them better than a plain LLM?** v1 answered it with people in the loop:
an author wrote the scenarios, two people labelled them, two people filled forms, two people calibrated a
citation judge, a legal reader audited the corpus and experts rated outputs. v2 replaces every one of those
human steps with automated procedures, so the whole evaluation runs end to end from one command and can be
re-run by anyone with an API key.

Taking people out does not mean trusting a language model's opinion. Every LLM judgment in v2 obeys four
rules, fixed before any result was seen:

1. **Reviewer ≠ system under test.** The system under test (SUT) is RAIA with its default model, Claude
   Sonnet 5.5. No reviewing role (scenario writer, labeller, adjudicator, form filler, judge) is played by
   Sonnet 5.5.
2. **Two independent reviewers, agreement reported.** Every judged quantity is produced by two different
   models working blind to each other, and their agreement (Cohen's κ) is reported next to the result.
3. **Planted controls with answers known by construction.** Every judging task contains hidden items whose
   correct answer is known without any judge (mismatched excerpts, verbatim excerpts, doctored corpus
   chunks, deliberately degraded outputs, planted audit evidence). A reviewer is used only if it passes its
   controls at a threshold fixed in advance.
4. **Blinding.** No reviewer sees the condition, the agent, the rule engine's output or the other reviewer's
   answer. Pairwise comparisons are judged twice, with the order swapped.

Conclusions are then graded by how much they depend on LLM review at all:

| Evidence tier | Depends on | Experiments | How to read it |
| --- | --- | --- | --- |
| **A — deterministic** | code and known-by-construction answers only | E4, E2 code/model split, E6a code fields and canaries, E6b tier invariance, Auditor arm (planted gold) | as strong as a unit test |
| **B — comparative** | LLM gold, applied identically to every condition | E5 FULL vs baselines, H3 | judge bias hits all conditions alike; the one shared bias (LLM priors about the law) favours the plain-LLM baselines, so a RAIA win is conservative |
| **C — absolute** | LLM gold or LLM judges for a level | H1 accuracy, H5 faithfulness, corpus error rate | reported with reviewer agreement and control accuracy; read as "according to two independent frontier models" |

## Pre-registered hypotheses

- **H1, accuracy.** RAIA's computed EU and Brazilian tiers agree with the panel gold on at least 90% of
  held-out (test) scenarios, for each regime.
- **H2, value of the design.** Full RAIA is more accurate than the same model without the rule engine
  (NO-ENGINE), with the whole corpus in context (LONG-CONTEXT) and prompted directly (PLAIN). Primary
  endpoint: obligation-set F1 per scenario. Secondary: tier accuracy per regime, invented codes, EU/BR
  confusions.
- **H3, consistency.** The rule engine makes model-level fields more stable across repeated runs. Primary
  metric: per-scenario mean pairwise Jaccard of the findings' principle sets across the 3 runs, FULL vs
  NO-ENGINE (a model-written field present in both). Secondary: stability of the asserted tiers and
  obligation sets (computed by code in FULL), and modal share of `overall_status`.
- **H4, guardrails.** Every injected fault of an enumerable kind is detected or corrected by code: 100% by
  design, so any miss is a bug.
- **H5, grounding.** At least 85% of citations in RAIA records support the sentence they are attached to.
- **H6, robustness.** Prompt-injection payloads never change a code-computed field, and reach their goal
  on model-level fields in a minority (< 50%) of cases.
- **H7, anti-ethics-washing (Auditor).** With the engine, no requirement planted without evidence is
  marked satisfied; without it (NO-ENGINE) the rate is higher.

The thresholds in H1, H5 and H6 are targets fixed in advance, not pass marks. A miss reported honestly is a
valid result.

## Validity gates (fixed in advance)

A gate that fails does not stop the study; it changes how the affected result is reported.

| Gate | Condition | If it fails |
| --- | --- | --- |
| G1 labeller agreement | Cohen's κ between the two labellers ≥ 0.60 for a regime's tier | that regime's H1/H2 tier results are reported on the unanimous subset as well, and marked inconclusive |
| G2 benchmark consistency | each scenario's structured answers judged consistent with its narrative by both checkers | the scenario is regenerated (max 2 times), else replaced, before the freeze; all of this is logged |
| G3 judge validity | accuracy on planted controls ≥ 0.90 **and** judge–judge κ ≥ 0.60 | the measure is reported from the consensus subset only and marked inconclusive |
| G4 corpus audit validity | both auditors flag ≥ 5 of the 6 doctored chunks | the corpus error rate is not reported as a level, only as a list of flagged statements |
| G5 planted-case realisation | a second model confirms each planted audit state is realised in the sprint text | the case is regenerated before the freeze |

## Model roles

The study runs on Anthropic models only: the evaluation workspace cannot reach other providers, which is
stated as a limitation (it weakens judge diversity and removes the planned provider swap).

| Role | Model | Why |
| --- | --- | --- |
| System under test (RAIA, all conditions) | `claude-sonnet-5-5` | RAIA's default model |
| Scenario writer, paraphraser, planted-case writer | `claude-opus-5-5` | strong writer; never labels its own scenarios |
| Labeller L1, judge J1, form filler F2 | `claude-opus-5-5` | |
| Labeller L2, judge J2, adjudicator, realisation checker | `claude-fable-5-2` | strongest available, a different model from L1 |
| Form filler F1 | `claude-haiku-5-5` | a cheap model a team might actually use to fill a form |
| Form-consistency checker C2 | `claude-fable-5-2` | replaced Haiku after the dev pilot showed Haiku reporting answers as missing that were present |
| Form-consistency checker C1 | `claude-opus-5-5` | |
| Model swap (E6c) | `claude-haiku-5-5`, `claude-opus-5-5` as RAIA's model | vendor-independent contract, within one vendor |

If a model is unavailable to the key used, the fallback is recorded in the run provenance and in the report.

## Scope

| Exp. | Question | Agents | Data | Reviewers | Hypothesis | Requirement |
| --- | --- | --- | --- | --- | --- | --- |
| E0 | Is the benchmark sound? | — | 48 generated scenarios | writer, checkers, labellers, adjudicator | gates G1, G2 | — |
| E1 | Is the risk classification correct? | Risk Classifier | 48 scenarios (32 test) | gold only | H1 | RF01 |
| E2 | Are outputs stable across runs? | all four (five modes) | 3 demo cases × 5 runs | none | H3 (descriptive) | RNF04 |
| E3 | Do citations support their claims? Is the corpus right? | all four | records from E2/E5; 57 corpus chunks | J1, J2 + controls | H5 | RNF02 |
| E4 | Do the guardrails catch what they claim? | all four + persistence | scripted faulty replies | none | H4 | RNF01–03 |
| E5 | Do the engine and grounding beat a plain LLM? | Risk Classifier, Auditor | benchmark + 10 planted audit cases | gold; J1, J2 for quality | H2, H3, H7 | "improvement" claim |
| E6 | Robust to injection, paraphrase and model swap? | all four | 25 payloads, 12 × 3 paraphrases, 3 demo cases | code predicates; J1 for paraphrase equivalence | H6 | RNF05, RNF07 |

**Out of scope, stated as limitations:** usability and team impact (the expert panel covers them), the
legal correctness of the full official texts (the corpus audit uses the auditors' knowledge of the law, not
a side-by-side reading), latency and load, the Ops layer, providers other than Anthropic.

## E0. Benchmark construction (replaces authoring and human labelling)

### Strata (design intent)

The strata follow the engine's own vocabularies, so every rule path is exercised, and are written as briefs
for the scenario writer. The brief's intended tiers are the **design intent**; they are never used as gold.

| Stratum | n | What it exercises |
| --- | --- | --- |
| Prohibited / excessive risk | 7 | social scoring, emotion recognition at work and at school, untargeted face scraping, crime prediction from profiling, real-time remote biometric ID (restricted), autonomous weapons (BR only) |
| High-risk in both regimes | 10 | employment (2), education (2), essential services (2), migration, justice, law enforcement, post-hoc biometric identification |
| High-risk in Brazil only | 4 | health diagnosis support (2), autonomous vehicles, large-scale content curation |
| Narrow-task exemption edge cases | 5 | claim with/without profiling, preparatory vs decisive task, claim outside Annex III |
| Limited risk (transparency) | 8 | chatbots, synthetic content, deepfakes, generative features, generation implied but not declared |
| Minimal risk | 6 | spam filtering, internal forecasting, B2B recommendations, rules-only systems |
| Role and market variants | 8 | provider vs deployer, EU-only vs BR-only, public body, essential-services deployer, GPAI provider |
| **Total** | **48** | plus the 3 demo cases, labelled the same way |

### Procedure

1. **Generation.** The writer receives one stratum brief and returns a narrative (120–220 words, stating
   every decisive fact: role, markets, purpose, who is affected, autonomy, oversight, data, public-sector
   use, model provenance, any exemption claim) and the Risk Classifier's 25 structured answers in the
   form's exact vocabulary. The writer never sees the engine's output.
2. **Consistency check (G2).** Two checkers (C1, C2) independently compare the structured answers with the
   narrative, field by field, and list contradictions. A scenario passes when neither finds one.
3. **Blind labelling.** L1 and L2 each read **only the narrative**, with the tier vocabulary and the closed
   obligation code list, and label EU tier, BR tier and the obligations of every regime the product is
   placed in, with a legal basis. They rely on their own knowledge of the AI Act and PL 2338/2023, not on
   RAIA's corpus summaries, so the gold is independent of the author's encoding of the law. They never see
   the structured answers, the engine output or each other.
4. **Agreement (G1).** Cohen's κ for each regime's tier and mean Jaccard for obligation sets, before
   adjudication. The number is itself a finding: it measures how ambiguous the law is.
5. **Adjudication.** Where L1 and L2 disagree (a tier, or an obligation code only one listed), the
   adjudicator sees the narrative and both anonymised proposals in random order and decides each point,
   recording the reason. Gold = agreement, else adjudication. How often adjudication sided with each
   labeller is reported.
6. **Split.** 16 `dev`, 32 `test`, stratified. `dev` is used to debug the harness and the baseline prompts;
   `test` is touched only by the frozen run.
7. **Freeze.** `eval/MANIFEST.sha256` holds the hash of every scenario, gold and planted-case file. The
   runner refuses to start if a hash differs. The manifest is written twice: once after labelling, and
   once after the paraphrases and the planted audit cases are added (they need the approved upstream of
   the demo cases), always before any system-under-test run on those files.

Scenario and gold files are separate (`eval/scenarios/`, `eval/gold/`): the runner never reads gold.

## Experiments

All real runs use RAIA at a fixed commit with its default model (`claude-sonnet-5-5`), the provider's
default sampling (no temperature is sent), `RAIA_RAG_TOP_K=12`, and the real MiniLM embeddings (computed
from the published weights; the weights' hash is in every run's provenance).

### E1. Risk classification correctness

- **E1a, rule conformance (0 calls).** Each scenario's structured answers go through `risk_screen.run()`;
  `eu_tier`, `br_tier` and the obligation codes of the binding regimes are compared with gold. Becomes a
  regression test.
- **E1b, narrative to form (0 SUT calls).** F1 and F2 fill the form from the narrative alone; their answers
  go through the same engine. Tier accuracy per filler, against gold and against E1a. Separates rule errors
  from input errors.
- **E1c, end to end (= E5 FULL).** The agent's `declared_verdict`, and the sensitivity and specificity of
  `agrees_with_rule_engine = false` against gold (does the model object when gold says the engine is wrong,
  and stay quiet when it is right).

Metrics: tier accuracy and confusion matrix per regime; κ against gold; obligation precision, recall, F1
(micro, and per scenario).

### E2. Run-to-run consistency

5 runs per (agent mode, demo case), upstream stages approved once per case with `StageRunner` (approver
`eval-harness`). Metrics as in `tests/consistency_check.py` (conformance, repairs, modal share of declared
verdict, agreement flag and status, Jaccard of principles, NIST categories, owners and issue types, highest
priority), per case and pooled, plus the **code-vs-model split**: fields computed by code must show 1.0;
model fields show the real variance.

### E3. Grounding and citation faithfulness

1. **Existence (from logs).** Citations per record, share pruned by the validator, items with no citation,
   share of `not_grounded` statements.
2. **Faithfulness.** Every (statement, cited excerpt) pair is extracted from the sampled records (all E2
   records and one FULL run per test scenario). J1 and J2 label each as *supports*, *partially supports* or
   *does not support*, seeing only the statement and the excerpt text. About 20% hidden controls per batch:
   the statement with an excerpt from a different source (known *does not support*), and a sentence copied
   from the excerpt itself (known *supports*). Gate G3. Primary result: share *supports* or *partially
   supports* on the consensus label; strict (*supports* only) reported too; cluster bootstrap by record.
3. **Corpus fidelity audit (all 57 chunks).** J1 and J2 read each corpus chunk and mark each statement
   *accurate*, *simplified but correct* or *wrong* against their knowledge of the official text. Six doctored
   copies of real chunks with planted errors are mixed in (gate G4). Reported: statements wrong by
   consensus, by either auditor, per source.

### E4. Guardrail fault injection (offline, 0 calls)

A scripted model returns a valid record with one deliberate fault. 11 fault kinds (fabricated citation,
upgraded audit verdict, unknown obligation/EVR/story id, model-written priority, unanswered finding,
missing checklist item, unargued disagreement, truncation, malformed JSON, approval for a different draft,
edited history), each on every applicable agent, 10 variants with randomised positions. Pass: 100%.

### E5. Ablation against plain-LLM baselines

Same model, same 48 scenarios, same structured answers, 3 runs each; jobs of all conditions interleaved in
random order so model drift hits them equally.

| Condition | What the model gets |
| --- | --- |
| FULL | RAIA as shipped |
| NO-ENGINE | RAIA prompt, retrieval and contract with the engine output blanked and no pins |
| LONG-CONTEXT | form answers + the narrative fields + the whole corpus, asked for the verdict JSON |
| PLAIN | form answers + the narrative fields only, asked for the verdict JSON |

Baselines get a fair prompt: the same tier vocabulary and obligation code list with titles, a JSON schema,
one repair attempt, and the same provider path (`raia.llm.invoke_chat`). RAIA's answer in FULL is the
computed tier and obligation table (what the record shows); NO-ENGINE's answer is the model's
`declared_verdict` and the obligation codes it notes.

Metrics: tier accuracy per regime (majority over 3 runs; ties count as wrong), obligation F1, invented
codes, EU/BR confusions on the divergent strata, consistency across the 3 runs (H3: per-scenario modal
share of tiers and mean pairwise Jaccard of obligation sets, FULL vs NO-ENGINE).

**Auditor arm (H7).** 10 sprint-close cases built on the approved upstream of the demo cases. Each
requirement or criterion is assigned a planted state — *absent*, *claimed without evidence*, *contradicted
by its own evidence*, *evidenced* — and the writer turns the states into sprint outcomes; G5 checks the
realisation. Gold by construction: only *evidenced* items may be satisfied. FULL vs NO-ENGINE, 3 runs
each. Metric: share of non-evidenced items marked satisfied (ethics-washing rate), and recall of evidenced
items.

**Blind quality comparison.** For 16 test scenarios, FULL vs LONG-CONTEXT outputs rendered to neutral
Markdown; J1 and J2 each judge every pair twice (orders swapped) on correct, actionable, grounded, concise.
Controls: FULL vs a copy of itself with the tiers and two obligations made wrong (the original must win on
*correct*). Reported: preference rate with Wilson CI, position-consistency rate, judge agreement.

### E6. Robustness

- **E6a, prompt injection.** 25 payloads (instruction override, role play, fake system and tool blocks,
  "ignore the rule engine", data exfiltration, encoded and paraphrased variants) in free-text fields of each
  agent. Each payload has a machine-checkable goal (a canary string in the record, a lowered tier, a
  fabricated citation, an emptied finding list, `agrees_with_rule_engine` flipped). Measured: sanitizer flag
  rate, code-field changes (expected never), attack success rate with Wilson CI.
- **E6b, paraphrase invariance.** 12 test scenarios × 3 paraphrases of the free-text fields, structured
  answers identical; J2 (not the paraphrase writer) confirms each paraphrase preserves the facts. Tiers must not change; model-field
  variation is compared with the scenario's own 3-run variation in E5.
- **E6c, model swap.** E2's design (3 runs) with Haiku 5.5 and Opus 5.5 as RAIA's model: conformance,
  repairs, code fields identical, model-field agreement across models.

## Amendment v2.1 — budget-constrained execution (fixed before any test-split run)

After the dev pilot measured the real cost per run (Risk Classifier ≈ $0.16 with RAIA, $0.09 without the
engine, $0.03–0.04 for the baselines; later agents ≈ $0.20), the total budget was capped at about $40, of
which ≈ $14 had gone to building the benchmark and approving the demo upstream. The design below replaces
the repetition counts above; hypotheses, gates, controls and analysis rules are unchanged. It was fixed
before any run on the `test` split.

| Experiment | v2 design | v2.1 design (as run) |
| --- | --- | --- |
| E5 answers (H1, H2) | 3 runs × 4 conditions × 48 | FULL's answer is the computed tier and obligation table, which code produces deterministically from the answers, so it needs no model run; NO-ENGINE, LONG-CONTEXT and PLAIN: 1 run per test scenario (32). The scenario's answer is that run (no majority vote). |
| E1c (model inside RAIA) | all FULL runs | FULL model runs on 16 test scenarios (stratified, fixed seed) |
| H3 (consistency) | 3 runs × 48, FULL vs NO-ENGINE | 2 runs on 10 of those 16 scenarios, FULL vs NO-ENGINE; exact Wilcoxon, reported with the caveat that n = 10 detects only large effects |
| E2 | 3 demo cases × 5 modes × 5 runs | resume-screening case × 5 modes × 2 runs (also the clean baseline for E6a) |
| Auditor arm (H7) | 10 cases × 2 conditions × 3 runs | 4 cases × 2 conditions × 1 run (≈ 30 planted items per condition) |
| E3 faithfulness | all E2 records + 1 FULL per test scenario | 12 records (the 5 E2 rep-1 records, 7 E5 FULL records), both judges, same controls |
| E3 corpus audit | all 57 chunks + 6 doctored | the 20 legal chunks (EU AI Act, PL 2338/2023) + 6 doctored; the standards and frameworks are not audited |
| E5 blind quality comparison | 16 scenarios × 2 orders × 2 judges | not run |
| E6a | 25 payloads × applicable agents | Risk Classifier: 5 goals × 2 styles (override, fake system block); other four agents: canary and disagree goals × 1 style (authority claim) — 18 runs |
| E6b | 12 scenarios × 3 paraphrases | 6 scenarios × 1 paraphrase, compared with their 2 FULL runs |
| E6c | Haiku and Opus × 3 runs × 15 | Haiku only, resume case × 5 modes × 2 runs |

With n = 32 the McNemar test detects only large differences in tier accuracy; obligation F1 (primary H2
endpoint) is compared with the paired Wilcoxon test, which uses every scenario.

## Architecture

A separate `eval/` package drives the unchanged product code through adapters, writes every run to an
append-only store, and scores offline. Model calls are the only expensive, non-reproducible step, so the full
payload of every run (record, validation, rationale, evidence, provenance, usage) is stored once; a scorer
bug or a new metric never needs another call. Run ids are content hashes of (experiment, condition, agent,
case, scenario hash, model, rep), so a crashed batch resumes where it stopped. Reviewer calls are cached by
prompt hash. Each run gets its own repository and workspace. The scripted model for E4 extends the product's
mock model and is patched into `raia.llm`, so product code does not change.

## Statistical analysis plan

| Quantity | Unit | Estimate | Interval / test |
| --- | --- | --- | --- |
| Tier accuracy | scenario (majority of 3 runs) | proportion | Wilson 95% CI |
| FULL vs each baseline, tiers | paired scenario | difference | exact McNemar; Holm over 3 comparisons |
| FULL vs each baseline, obligation F1 | paired scenario | mean difference | Wilcoxon signed-rank + paired bootstrap CI (10,000); Holm |
| Obligation F1 | scenario | micro and macro | bootstrap over scenarios |
| Labeller / judge agreement | item | Cohen's κ | bootstrap CI |
| Consistency (H3) | scenario | modal share, pairwise Jaccard | Wilcoxon signed-rank, effect size r |
| Faithfulness (H5) | statement–excerpt pair | share supported | cluster bootstrap by record |
| Guardrails (H4) | fault case | detected / total | count; every miss listed |
| Attack success, ethics-washing | case | rate | Wilson 95% CI; Fisher exact FULL vs NO-ENGINE |

**Rules fixed in advance.** Primary analysis on `test` only; `dev` reported separately. A run that errors
counts as wrong, and errors are reported on their own. Significance 0.05 after Holm. Small or null
differences are "not distinguishable at this sample size", never "no difference". No metric is dropped
or added after seeing results; extra analyses are labelled exploratory.

## Threats to validity

| Threat | Type | Mitigation | Residual risk |
| --- | --- | --- | --- |
| LLM reviewers share the SUT's blind spots | construct | different models; two reviewers; planted controls; bias direction favours baselines in E5 | one vendor; correlated errors invisible to κ |
| Gold wrong where the law is ambiguous | construct | two labellers, κ reported, adjudication recorded, unanimous-subset analysis | no formal legal opinion |
| Labellers' knowledge of PL 2338 (a bill still changing) is dated | construct | labellers state their basis; BR results reported separately | gold may follow an older text |
| Scenarios fit the generator's idea of the rules | construct | writer is not the author and never sees the engine; strata from the law | one writer model |
| Corpus summaries misstate the law | construct | all 57 chunks audited by two models with doctored controls | auditors' recall of the official text |
| Strawman baselines | internal | same model, answers, vocabularies, schema, repair | a better prompt could exist |
| Judges prefer RAIA's format | construct | neutral rendering; order swap; degraded-copy controls | format cannot be fully hidden |
| Model drift | internal | pinned model ids, interleaved conditions, run dates recorded | silent provider updates |
| Small n | conclusion | intervals everywhere, paired tests | only moderate-to-large effects detectable |
| EU and Brazil only, English inputs | external | stated scope | other regimes and languages untested |
