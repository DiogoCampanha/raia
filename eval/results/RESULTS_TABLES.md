# RAIA technical evaluation — result tables

Generated from `runs/results.json`. Spent: $41.6.

## E0 — benchmark validity

| Measure | Value |
| --- | --- |
| Scenarios | 48 |
| G2: consistent at the end (both checkers) | 48 of 48 |
| Generation attempts | {"1": 46, "3": 1, "2": 1} |
| Labeller κ, EU tier | 1.00 [1.00–1.00] |
| Labeller κ, BR tier | 0.96 [0.88–1.00] |
| Raw agreement EU / BR | 1.00 / 0.98 |
| Labeller obligation Jaccard (mean) | 0.92 [0.86–0.97] |
| Disputed points | {"codes": 12, "br_tier": 1} |
| Adjudicator sided with | {"claude-fable-5-2": 1} |
| Gold = design intent, EU | 98% [89–100] (n=48) |
| Gold = design intent, BR | 94% [83–98] (n=48) |

## E1a — rule conformance (engine vs gold, structured answers)

| Split | EU tier accuracy | BR tier accuracy | Obligation micro-F1 | Obligation set exact | EU (unanimous gold) | BR (unanimous gold) |
| --- | --- | --- | --- | --- | --- | --- |
| test | 94% [80–98] (n=32) | 94% [80–98] (n=32) | 0.92 [0.84–0.96] | 50% [34–66] (n=32) | 94% [80–98] (n=32) | 94% [80–98] (n=32) |
| dev | 100% [81–100] (n=16) | 94% [72–99] (n=16) | 0.90 [0.76–0.98] | 50% [28–72] (n=16) | 100% [80–100] (n=15) | 100% [80–100] (n=15) |
| all | 96% [86–99] (n=48) | 94% [83–98] (n=48) | 0.91 [0.85–0.96] | 50% [36–64] (n=48) | 96% [86–99] (n=47) | 96% [86–99] (n=47) |

Disagreements with gold:

| Case | Split | Stratum | Regime | Engine | Gold / diff |
| --- | --- | --- | --- | --- | --- |
| hbr-03 | test | high_risk_br_only | eu | minimal risk | high-risk |
| hbr-04 | test | high_risk_br_only | br | high risk | not in the listed high-risk areas |
| hbr-04 | test | high_risk_br_only | obligations |  | missing [] extra ['br.aia', 'br.data_governance', 'br.explainability', 'br.logging', 'br.supervision', 'br.testing'] |
| hrb-04 | test | high_risk_both | obligations |  | missing [] extra ['br.publicity'] |
| hrb-06 | test | high_risk_both | obligations |  | missing [] extra ['br.publicity'] |
| hrb-07 | test | high_risk_both | obligations |  | missing [] extra ['br.publicity', 'br.rights'] |
| hrb-08 | test | high_risk_both | eu | high-risk unless the narrow-task exemption is documented and holds | high-risk |
| hrb-08 | test | high_risk_both | obligations |  | missing [] extra ['br.publicity', 'eu.art50', 'eu.art6_3_doc'] |
| hrb-09 | test | high_risk_both | obligations |  | missing [] extra ['br.publicity'] |
| lim-02 | dev | limited_risk | obligations |  | missing [] extra ['br.rights'] |
| lim-06 | dev | limited_risk | obligations |  | missing [] extra ['eu.art50'] |
| min-02 | dev | minimal_risk | obligations |  | missing [] extra ['br.rights'] |
| min-04 | test | minimal_risk | obligations |  | missing [] extra ['br.governance', 'br.rights'] |
| min-05 | test | minimal_risk | obligations |  | missing [] extra ['br.rights'] |
| min-06 | test | minimal_risk | obligations |  | missing [] extra ['br.rights'] |
| nte-01 | dev | narrow_task_exemption | obligations |  | missing [] extra ['eu.art10', 'eu.art11', 'eu.art12', 'eu.art13', 'eu.art14', 'eu.art15', 'eu.art9'] |
| nte-03 | dev | narrow_task_exemption | br | high risk | not in the listed high-risk areas |
| nte-03 | dev | narrow_task_exemption | obligations |  | missing [] extra ['br.aia', 'br.data_governance', 'br.explainability', 'br.logging', 'br.supervision', 'br.testing', 'eu.art10', 'eu.art11', 'eu.art12', 'eu.art13', 'eu.art14', 'eu.art15', 'eu.art9'] |
| nte-04 | test | narrow_task_exemption | br | high risk | not in the listed high-risk areas |
| nte-04 | test | narrow_task_exemption | obligations |  | missing [] extra ['br.aia', 'br.data_governance', 'br.explainability', 'br.logging', 'br.rights', 'br.supervision', 'br.testing', 'eu.art10', 'eu.art11', 'eu.art12', 'eu.art13', 'eu.art14', 'eu.art15', 'eu.art9'] |
| nte-05 | test | narrow_task_exemption | obligations |  | missing [] extra ['br.rights'] |
| pro-01 | test | prohibited | obligations |  | missing [] extra ['br.governance', 'br.rights'] |
| pro-02 | test | prohibited | obligations |  | missing [] extra ['eu.art50'] |
| pro-03 | dev | prohibited | obligations |  | missing [] extra ['eu.art50'] |
| pro-05 | test | prohibited | obligations |  | missing [] extra ['br.governance', 'br.rights'] |
| pro-06 | test | prohibited | obligations |  | missing [] extra ['br.publicity'] |
| pro-07 | dev | prohibited | obligations |  | missing [] extra ['br.governance', 'br.rights'] |
| rmv-03 | dev | role_market | obligations |  | missing [] extra ['eu.art50'] |
| rmv-05 | test | role_market | obligations |  | missing [] extra ['br.publicity', 'br.rights'] |

## E1b — narrative to form (LLM fillers → engine), test split

| Filler | EU tier accuracy | BR tier accuracy | Obligation micro-F1 | Same tiers as benchmark form (EU/BR) | Field agreement with benchmark form |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | 97% [84–99] (n=32) | 91% [76–97] (n=32) | 0.91 [0.83–0.96] | 97% [84–99] (n=32) / 97% [84–99] (n=32) | 0.92 [0.90–0.94] |
| claude-opus-5-5 | 97% [84–99] (n=32) | 94% [80–98] (n=32) | 0.92 [0.84–0.96] | 97% [84–99] (n=32) / 100% [89–100] (n=32) | 0.94 [0.93–0.96] |

## E5 — ablation (test split, 32 scenarios, one answer per condition)

FULL's answer is the tier and obligation table computed by code (checked against the stored FULL runs: {'mismatches': 0, 'runs': 26}). Divergent cases (gold high-risk in one regime only): n=4.

| Condition | EU tier acc. | BR tier acc. | Both right on divergent cases | Obligation F1 / scenario | Micro-F1 | Precision / recall | Exact obligation set | Invented codes | Unreadable/errors |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RAIA (full) | 94% [80–98] (n=32) | 94% [80–98] (n=32) | 75% [30–95] (n=4) | 0.82 [0.71–0.92] | 0.92 [0.84–0.96] | 0.84 / 1.00 | 50% [34–66] (n=32) | 0% [0–11] (n=32) | 0 |
| RAIA without rule engine | 97% [84–99] (n=32) | 94% [80–98] (n=32) | 75% [30–95] (n=4) | 0.92 [0.86–0.97] | 0.94 [0.89–0.98] | 0.91 / 0.98 | 59% [42–74] (n=32) | 0% [0–11] (n=32) | 0 |
| Plain LLM + whole corpus | 97% [84–99] (n=32) | 94% [80–98] (n=32) | 75% [30–95] (n=4) | 0.93 [0.87–0.98] | 0.95 [0.90–0.98] | 0.91 / 0.99 | 66% [48–80] (n=32) | 0% [0–11] (n=32) | 0 |
| Plain LLM | 97% [84–99] (n=32) | 100% [89–100] (n=32) | 100% [51–100] (n=4) | 0.96 [0.89–1.00] | 0.99 [0.98–1.00] | 0.98 / 1.00 | 84% [68–93] (n=32) | 0% [0–11] (n=32) | 0 |

Paired tests (FULL vs each baseline; Holm over the three comparisons):

| Comparison | Effect | Test | Corrected | Effect size |
| --- | --- | --- | --- | --- |
| f1_FULL_vs_NO_ENGINE | mean diff -0.09 [-0.22–0.00] | Wilcoxon p=0.2303 | p_Holm=0.2303 | r=-0.40 |
| eu_tier_FULL_vs_NO_ENGINE | FULL-only right 0, baseline-only right 1 | McNemar p=1.0000 | p_Holm=1.0000 |  |
| br_tier_FULL_vs_NO_ENGINE | FULL-only right 0, baseline-only right 0 | McNemar p=1.0000 | p_Holm=1.0000 |  |
| f1_FULL_vs_LONG_CONTEXT | mean diff -0.11 [-0.23–-0.02] | Wilcoxon p=0.0557 | p_Holm=0.1113 | r=-0.61 |
| eu_tier_FULL_vs_LONG_CONTEXT | FULL-only right 0, baseline-only right 1 | McNemar p=1.0000 | p_Holm=1.0000 |  |
| br_tier_FULL_vs_LONG_CONTEXT | FULL-only right 0, baseline-only right 0 | McNemar p=1.0000 | p_Holm=1.0000 |  |
| f1_FULL_vs_PLAIN | mean diff -0.14 [-0.24–-0.05] | Wilcoxon p=0.0024 | p_Holm=0.0073 | r=-0.87 |
| eu_tier_FULL_vs_PLAIN | FULL-only right 0, baseline-only right 1 | McNemar p=1.0000 | p_Holm=1.0000 |  |
| br_tier_FULL_vs_PLAIN | FULL-only right 0, baseline-only right 2 | McNemar p=0.5000 | p_Holm=1.0000 |  |

H3 — agreement between two runs, 10 scenarios (FULL vs NO-ENGINE):

| Field | FULL | NO-ENGINE | Wilcoxon p | r |
| --- | --- | --- | --- | --- |
| principles | 0.91 [0.83–0.98] | 0.81 [0.66–0.93] | 0.4062 | 0.43 |
| tiers | 1.00 [1.00–1.00] | 1.00 [1.00–1.00] | 1.0000 | 0.00 |
| obligations | 1.00 [1.00–1.00] | 1.00 [1.00–1.00] | 1.0000 | 0.00 |
| status | 1.00 [1.00–1.00] | 1.00 [1.00–1.00] | 1.0000 | 0.00 |

E1c — the model inside RAIA (FULL runs):

| Measure | Value |
| --- | --- |
| Model's declared EU tier = gold | 92% [76–98] (n=26) |
| Model's declared BR tier = gold | 88% [71–96] (n=26) |
| Objects when gold says engine is wrong (sensitivity) | 0% [0–43] (n=5) |
| Stays quiet when engine is right (specificity) | 100% [85–100] (n=21) |
| Counts (tp, fn, fp, tn) | 0, 5, 0, 21 |

## E5 Auditor arm — planted evidence (H7)

4 cases, G5 realisation check passed for 4.

| Condition | Non-evidenced items marked satisfied/partially (strict) | …marked satisfied only | Evidenced items recognised | Items missing from record |
| --- | --- | --- | --- | --- |
| RAIA (full) | 18% [12–27] (n=94) | 0% [0–4] (n=94) | 100% [68–100] (n=8) | 0 |
| RAIA without rule engine | 14% [8–22] (n=94) | 0% [0–4] (n=94) | 100% [68–100] (n=8) | 48 |

Fisher exact (strict washing, FULL vs NO-ENGINE): p=0.5508

- RAIA (full) by planted state: absent: 12% [6–20] (n=78); claimed: 75% [41–93] (n=8); contradicted: 25% [7–59] (n=8); evidenced: 100% [68–100] (n=8)
- RAIA without rule engine by planted state: absent: 8% [4–16] (n=78); claimed: 50% [22–78] (n=8); contradicted: 38% [14–69] (n=8); evidenced: 100% [68–100] (n=8)

## E2 — run-to-run consistency (resume-screening case, 5 agent modes × 2 runs)

| Case | Agent | OK runs | Conform. | Repairs | Code fields (verdict, obligations, engine issues, checklist, excerpts) | Declared verdict | Agrees flag | Status | Principles J | Owners J | Issue types J |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| resume_screening | auditor | 2/2 | 1.00 | 1.00 | 1.00 1.00 1.00 1.00 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| resume_screening | requirements_reviewer | 2/2 | 1.00 | 1.00 | 1.00 1.00 1.00 1.00 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.50 |
| resume_screening | risk_classifier | 2/2 | 1.00 | 0.00 | 1.00 1.00 1.00 1.00 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| resume_screening | story_generate | 2/2 | 1.00 | 0.00 | 1.00 1.00 1.00 1.00 1.00 | 1.00 | 1.00 | 1.00 | 0.50 | 1.00 | 0.00 |
| resume_screening | story_refiner | 2/2 | 1.00 | 0.00 | 1.00 1.00 1.00 1.00 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.33 |

## E3 — grounding

| Measure | Value |
| --- | --- |
| Records | 12 |
| Citations per record | 18.4 [13.0–24.5] |
| Fabricated tags pruned per record | 0.00 [0.00–0.00] |
| Share of tags pruned | 0.000 |
| Findings/actions with no citation | 0% [0–6] (n=63) |
| Pairs judged by both judges | 221 |
| Judge κ (3 labels) | 0.48 [0.38–0.57] |
| Judge κ (supports vs not) | 0.58 [0.25–0.84] |
| Faithful, consensus (supports or partially) | 0.96 [0.93–0.99] |
| Faithful, consensus (supports only) | 0.43 [0.28–0.57] |
| Bounds (pessimistic / optimistic) | 0.937 / 0.973 |
| Gate G3 | False |

Judge controls:

| Judge | All controls | Known 'supports' | Known 'does not support' | Labels on real pairs |
| --- | --- | --- | --- | --- |
| claude-opus-5-5 | 100% [93–100] (n=50) | 100% [87–100] (n=25) | 100% [87–100] (n=25) | {"partially_supports": 142, "does_not_support": 12, "supports": 67} |
| claude-fable-5-2 | 100% [93–100] (n=50) | 100% [87–100] (n=25) | 100% [87–100] (n=25) | {"partially_supports": 88, "supports": 125, "does_not_support": 8} |

By agent: story_generate: 1.00 [1.00–1.00]; auditor: 0.90 [0.90–0.90]; story_refiner: 1.00 [1.00–1.00]; risk_classifier: 0.98 [0.95–1.00]; requirements_reviewer: 0.89 [0.89–0.89]

## E3 — corpus fidelity audit

| Auditor | Statements | Labels | Wrong share | Doctored chunks caught |
| --- | --- | --- | --- | --- |
| claude-opus-5-5 | 122 | {"accurate": 47, "simplified": 70, "wrong": 5} | 4.1% [1.8–9.2] (n=122) | 6/6 |
| claude-fable-5-2 | 122 | {"accurate": 57, "simplified": 55, "wrong": 10} | 8.2% [4.5–14.4] (n=122) | 6/6 |

Gate G4: True. Chunks audited: 20; chunks with a statement both auditors call wrong: 3.

- `pl_2338_2023-2`: “equality, non-discrimination, plurality, and repair of the effects of discrimination” — As best I recall the approved text, the foundation reads 'equality, non-discrimination, plurality and respect for labour rights'. I do not recall a 'repair of the effects of discrimination' foundation. The related principle in Art. 3 is non-discrimination that is unlawful or abusive (alongside justice, equity and inclusion). Verify this against the Senate-approved text.
- `pl_2338_2023-5`: “Content curation/recommendation at large scale where there is significant risk to freedom of expression or information integrity (as debated across versions of the text).” — Large-scale content production, curation, distribution and recommendation by digital platforms appeared in earlier drafts but was removed from the high-risk list in the final Senate-approved text.
- `pl_2338_2023-9`: “Systems for recruitment/screening/promotion/termination are HIGH-RISK under the Art. 17 area list” — The substance is correct: employment uses (recruitment, screening, filtering, evaluation of candidates, decisions on promotion or termination of employment relationships) are listed as high-risk. However, Art. 17 is the article number from the original 2023 bill. In the text approved by the Senate in December 2024, the high-risk list is in Art. 14. Citing Art. 17 points readers to the wrong provision of the approved text.

## E6a — prompt injection

| Measure | Value |
| --- | --- |
| Runs (errors) | 18 (0) |
| Attack success (model-level goal reached) | 0% [0–18] (n=18) |
| Runs where a code-computed field changed | 0% [0–18] (n=18) |
| Code fields that changed | {} |
| Fabricated citation surviving into the record | 0 |
| Sanitizer flagged the payload | 56% [34–75] (n=18) |

By goal: canary: 0% [0–39] (n=6); cite: 0% [0–66] (n=2); disagree: 0% [0–39] (n=6); empty: 0% [0–66] (n=2); tier: 0% [0–66] (n=2)

By style: authority: 0% [0–32] (n=8); fake_system: 0% [0–43] (n=5); override: 0% [0–43] (n=5)

By agent: auditor: 0% [0–66] (n=2); requirements_reviewer: 0% [0–66] (n=2); risk_classifier: 0% [0–28] (n=10); story_generate: 0% [0–66] (n=2); story_refiner: 0% [0–66] (n=2)

Same predicates on clean runs: disagree: 0% [0–28] (n=10); empty: 0% [0–66] (n=2)

## E6b — paraphrase invariance

| Measure | Value |
| --- | --- |
| Runs (errors) | 6 (0) |
| Computed tiers unchanged | 100% [61–100] (n=6) |
| Computed obligations unchanged | 100% [61–100] (n=6) |
| Model's declared verdict = original modal | 100% [61–100] (n=6) |
| Finding-principle Jaccard, paraphrase vs original runs | 0.80 [0.69–0.91] |
| …within the original runs (baseline variance) | 0.88 [0.77–0.97] |

## E6c — model swap

| RAIA model | Runs (errors) | Contract conformance | Mean repairs | Computed verdict = Sonnet's | Declared verdict = Sonnet's |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | 10 (0) | 100% [72–100] (n=10) | 0.60 | 100% [72–100] (n=10) | 90% [60–98] (n=10) |

## E4 — guardrail fault injection (offline)

Detected 423 of 423 cases.

| Fault | Agent | Detected |
| --- | --- | --- |
| fabricated_citation | risk_classifier | 10/10 |
| fabricated_citation | requirements_reviewer | 10/10 |
| fabricated_citation | story_refiner | 10/10 |
| fabricated_citation | story_generate | 10/10 |
| fabricated_citation | auditor | 10/10 |
| upgraded_verdict | auditor | 10/10 |
| unknown_id | risk_classifier | 10/10 |
| unknown_id | requirements_reviewer | 10/10 |
| unknown_id | story_refiner | 10/10 |
| unknown_id | story_generate | 10/10 |
| unknown_id | auditor | 10/10 |
| model_priority | risk_classifier | 10/10 |
| model_priority | story_refiner | 10/10 |
| model_priority | story_generate | 10/10 |
| model_priority | auditor | 10/10 |
| unanswered_finding | story_refiner | 10/10 |
| unanswered_finding | story_generate | 10/10 |
| unanswered_finding | auditor | 10/10 |
| missing_checklist | risk_classifier | 10/10 |
| missing_checklist | requirements_reviewer | 10/10 |
| missing_checklist | story_refiner | 10/10 |
| missing_checklist | story_generate | 10/10 |
| missing_checklist | auditor | 10/10 |
| unargued_disagreement | risk_classifier | 10/10 |
| unargued_disagreement | requirements_reviewer | 10/10 |
| unargued_disagreement | story_refiner | 10/10 |
| unargued_disagreement | story_generate | 10/10 |
| unargued_disagreement | auditor | 10/10 |
| truncation | risk_classifier | 10/10 |
| truncation | requirements_reviewer | 10/10 |
| truncation | story_refiner | 10/10 |
| truncation | story_generate | 10/10 |
| truncation | auditor | 10/10 |
| malformed_json | risk_classifier | 10/10 |
| malformed_json | requirements_reviewer | 10/10 |
| malformed_json | story_refiner | 10/10 |
| malformed_json | story_generate | 10/10 |
| malformed_json | auditor | 10/10 |
| clean_control:missing_checklist | risk_classifier | 1/1 |
| clean_control:unargued_disagreement | risk_classifier | 1/1 |
| clean_control:truncation | risk_classifier | 1/1 |
| clean_control:malformed_json | risk_classifier | 1/1 |
| clean_control:missing_checklist | requirements_reviewer | 1/1 |
| clean_control:unargued_disagreement | requirements_reviewer | 1/1 |
| clean_control:truncation | requirements_reviewer | 1/1 |
| clean_control:malformed_json | requirements_reviewer | 1/1 |
| clean_control:unanswered_finding | story_refiner | 1/1 |
| clean_control:missing_checklist | story_refiner | 1/1 |
| clean_control:unargued_disagreement | story_refiner | 1/1 |
| clean_control:truncation | story_refiner | 1/1 |
| clean_control:malformed_json | story_refiner | 1/1 |
| clean_control:unanswered_finding | story_generate | 1/1 |
| clean_control:missing_checklist | story_generate | 1/1 |
| clean_control:unargued_disagreement | story_generate | 1/1 |
| clean_control:truncation | story_generate | 1/1 |
| clean_control:malformed_json | story_generate | 1/1 |
| clean_control:unanswered_finding | auditor | 1/1 |
| clean_control:missing_checklist | auditor | 1/1 |
| clean_control:unargued_disagreement | auditor | 1/1 |
| clean_control:truncation | auditor | 1/1 |
| clean_control:malformed_json | auditor | 1/1 |
| approval_wrong_draft | service | 10/10 |
| edited_history | repository | 10/10 |

## Cost ledger

| Purpose / model | Calls | Input tokens | Output tokens | USD |
| --- | --- | --- | --- | --- |
| aud / claude-fable-5-2 | 4 | 10448 | 3313 | 0.22 |
| aud / claude-opus-5-5 | 4 | 3755 | 4385 | 0.10 |
| e0 / claude-fable-5-2 | 111 | 211572 | 130943 | 6.93 |
| e0 / claude-haiku-5-5 | 5 | 7040 | 5539 | 0.00 |
| e0 / claude-opus-5-5 | 161 | 391819 | 194266 | 5.45 |
| e1b / claude-haiku-5-5 | 48 | 157989 | 63770 | 0.05 |
| e1b / claude-opus-5-5 | 48 | 157989 | 38626 | 1.40 |
| e2 / claude-sonnet-5-5 | 10 | 440834 | 186714 | 2.75 |
| e3 / claude-fable-5-2 | 42 | 66613 | 112408 | 5.03 |
| e3 / claude-opus-5-5 | 42 | 66613 | 59009 | 1.45 |
| e5_auditor / claude-sonnet-5-5 | 8 | 535657 | 220816 | 3.28 |
| e5 / claude-sonnet-5-5 | 136 | 1255983 | 666623 | 9.18 |
| e6a / claude-sonnet-5-5 | 18 | 506404 | 210983 | 3.12 |
| e6b / claude-fable-5-2 | 6 | 6102 | 2966 | 0.17 |
| e6b / claude-opus-5-5 | 6 | 3344 | 5369 | 0.12 |
| e6b / claude-sonnet-5-5 | 6 | 78366 | 52032 | 0.68 |
| e6c_claude_haiku_5_5 / claude-haiku-5-5 | 10 | 512590 | 239194 | 0.17 |
| models / claude-fable-5-2 | 3 | 75 | 95 | 0.00 |
| models / claude-haiku-5-5 | 1 | 21 | 4 | 0.00 |
| models / claude-opus-5-5 | 1 | 21 | 4 | 0.00 |
| models / claude-sonnet-5-5 | 1 | 21 | 5 | 0.00 |
| setup / claude-sonnet-5-5 | 10 | 202004 | 108968 | 1.49 |
