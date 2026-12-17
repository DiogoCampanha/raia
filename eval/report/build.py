"""
eval.report.build
=================

Turns ``runs/results.json`` into the tables and figures of the technical
evaluation: ``RESULTS_TABLES.md`` (every number with its interval and n) and
PNG figures. The narrative write-up is kept separate (``eval/RESULTS.md``) so
it can be written by a person from these tables.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..harness.env import EVAL_DIR, RUNS_DIR

COND_ORDER = ["FULL", "NO_ENGINE", "LONG_CONTEXT", "PLAIN"]
COND_LABEL = {"FULL": "RAIA (full)", "NO_ENGINE": "RAIA without rule engine",
              "LONG_CONTEXT": "Plain LLM + whole corpus", "PLAIN": "Plain LLM"}
COLORS = {"FULL": "#257de0", "NO_ENGINE": "#f47230", "LONG_CONTEXT": "#00b894", "PLAIN": "#f2a600"}


def pct(ci: Optional[Dict[str, Any]], nd: int = 0) -> str:
    if not ci or ci.get("p") is None:
        return "n/a"
    return f"{100 * ci['p']:.{nd}f}% [{100 * ci['lo']:.{nd}f}–{100 * ci['hi']:.{nd}f}] (n={ci['n']})"


def trip(t, nd: int = 2) -> str:
    if not t or t[0] is None or t[0] != t[0]:
        return "n/a"
    return f"{t[0]:.{nd}f} [{t[1]:.{nd}f}–{t[2]:.{nd}f}]"


def num(x, nd: int = 3) -> str:
    return "n/a" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def table(headers: List[str], rows: List[List[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def tables(res: Dict[str, Any]) -> str:
    md: List[str] = ["# RAIA technical evaluation — result tables", "",
                     f"Generated from `runs/results.json`. Spent: ${res.get('spent_usd')}.", ""]

    e0 = res.get("e0") or {}
    if "error" not in e0:
        md += ["## E0 — benchmark validity", ""]
        ag = e0.get("agreement_all") or {}
        md.append(table(["Measure", "Value"], [
            ["Scenarios", e0.get("n")],
            ["G2: consistent at the end (both checkers)", f"{e0.get('g2_pass')} of {e0.get('n')}"],
            ["Generation attempts", json.dumps(e0.get("attempts"))],
            ["Labeller κ, EU tier", trip((ag.get("eu") or {}).get("kappa") and
                                         ((ag["eu"]["kappa"], ag["eu"]["lo"], ag["eu"]["hi"])))],
            ["Labeller κ, BR tier", trip((ag.get("br") or {}).get("kappa") and
                                         ((ag["br"]["kappa"], ag["br"]["lo"], ag["br"]["hi"])))],
            ["Raw agreement EU / BR", f"{num((ag.get('eu') or {}).get('raw_agreement'), 2)} / "
                                      f"{num((ag.get('br') or {}).get('raw_agreement'), 2)}"],
            ["Labeller obligation Jaccard (mean)", trip(ag.get("obligations_mean_jaccard"))],
            ["Disputed points", json.dumps(e0.get("disputes"))],
            ["Adjudicator sided with", json.dumps(e0.get("adjudicator_sided_with"))],
            ["Gold = design intent, EU", pct(e0.get("intent_agreement_eu"))],
            ["Gold = design intent, BR", pct(e0.get("intent_agreement_br"))],
        ]))
        md.append("")

    e1a = res.get("e1a") or {}
    if "error" not in e1a:
        md += ["## E1a — rule conformance (engine vs gold, structured answers)", ""]
        rows = []
        for split in ("test", "dev", "all"):
            b = e1a.get(split) or {}
            rows.append([split, pct(b.get("eu")), pct(b.get("br")),
                         trip((b.get("obligations") or {}).get("micro_f1")),
                         pct((b.get("obligations") or {}).get("exact_match")),
                         pct((b.get("eu") or {}).get("unanimous_subset")),
                         pct((b.get("br") or {}).get("unanimous_subset"))])
        md.append(table(["Split", "EU tier accuracy", "BR tier accuracy", "Obligation micro-F1",
                         "Obligation set exact", "EU (unanimous gold)", "BR (unanimous gold)"], rows))
        md += ["", "Disagreements with gold:", ""]
        md.append(table(["Case", "Split", "Stratum", "Regime", "Engine", "Gold / diff"],
                        [[e["case"], e["split"], e["stratum"], e["regime"], e.get("engine", ""),
                          e.get("gold", "") if e["regime"] != "obligations" else
                          f"missing {e['missing']} extra {e['extra']}"] for e in e1a.get("errors") or []]))
        md.append("")

    e1b = res.get("e1b") or {}
    if e1b and "error" not in e1b:
        md += ["## E1b — narrative to form (LLM fillers → engine), test split", ""]
        md.append(table(["Filler", "EU tier accuracy", "BR tier accuracy", "Obligation micro-F1",
                         "Same tiers as benchmark form (EU/BR)", "Field agreement with benchmark form"],
                        [[f, pct(b.get("eu")), pct(b.get("br")), trip((b.get("obligations") or {}).get("micro_f1")),
                          f"{pct(b['same_tiers_as_E1a']['eu'])} / {pct(b['same_tiers_as_E1a']['br'])}",
                          trip(b.get("field_agreement_with_benchmark_form"))] for f, b in e1b.items()]))
        md.append("")

    e5 = res.get("e5_test") or {}
    conds = e5.get("conditions") or {}
    if conds:
        md += [f"## E5 — ablation (test split, {e5.get('n_scenarios')} scenarios, one answer per condition)", "",
               "FULL's answer is the tier and obligation table computed by code (checked against the stored FULL "
               f"runs: {e5.get('full_runs_matching_engine')}). Divergent cases (gold high-risk in one regime only): "
               f"n={e5.get('divergent_n')}.", ""]
        md.append(table(["Condition", "EU tier acc.", "BR tier acc.", "Both right on divergent cases",
                         "Obligation F1 / scenario", "Micro-F1", "Precision / recall", "Exact obligation set",
                         "Invented codes", "Unreadable/errors"],
                        [[COND_LABEL[c], pct(conds[c].get("eu_tier_accuracy")), pct(conds[c].get("br_tier_accuracy")),
                          pct(conds[c].get("divergent_both_right")), trip(conds[c].get("obligation_f1_per_scenario")),
                          trip(conds[c].get("obligation_micro_f1")),
                          f"{num(conds[c].get('obligation_precision'), 2)} / {num(conds[c].get('obligation_recall'), 2)}",
                          pct(conds[c].get("obligation_exact")), pct(conds[c].get("invented_codes")),
                          conds[c].get("errors_or_unreadable")]
                         for c in COND_ORDER if c in conds]))
        tests = e5.get("tests") or {}
        md += ["", "Paired tests (FULL vs each baseline; Holm over the three comparisons):", ""]
        rows = []
        for k, t in tests.items():
            if k.startswith("f1_"):
                rows.append([k, f"mean diff {trip(t.get('diff_ci'))}", f"Wilcoxon p={num(t.get('p'), 4)}",
                             f"p_Holm={num(t.get('p_holm'), 4)}", f"r={num(t.get('r'), 2)}"])
            else:
                rows.append([k, f"FULL-only right {t['full_only_right']}, baseline-only right {t['base_only_right']}",
                             f"McNemar p={num(t.get('p'), 4)}", f"p_Holm={num(t.get('p_holm'), 4)}", ""])
        md.append(table(["Comparison", "Effect", "Test", "Corrected", "Effect size"], rows))
        h3 = e5.get("h3") or {}
        if h3.get("scenarios"):
            md += ["", f"H3 — agreement between two runs, {len(h3['scenarios'])} scenarios (FULL vs NO-ENGINE):", ""]
            md.append(table(["Field", "FULL", "NO-ENGINE", "Wilcoxon p", "r"],
                            [[k, trip(h3[k]["FULL"]), trip(h3[k]["NO_ENGINE"]), num(h3[k]["test"].get("p"), 4),
                              num(h3[k]["test"].get("r"), 2)] for k in ("principles", "tiers", "obligations", "status")
                             if k in h3]))
        e1c = e5.get("e1c")
        if e1c:
            d = e1c["disagreement"]
            md += ["", "E1c — the model inside RAIA (FULL runs):", ""]
            md.append(table(["Measure", "Value"], [
                ["Model's declared EU tier = gold", pct(e1c["declared"].get("eu"))],
                ["Model's declared BR tier = gold", pct(e1c["declared"].get("br"))],
                ["Objects when gold says engine is wrong (sensitivity)", pct(d["sensitivity"])],
                ["Stays quiet when engine is right (specificity)", pct(d["specificity"])],
                ["Counts (tp, fn, fp, tn)", f"{d['tp']}, {d['fn']}, {d['fp']}, {d['tn']}"]]))
        md.append("")

    aud = res.get("auditor") or {}
    if aud.get("conditions"):
        md += ["## E5 Auditor arm — planted evidence (H7)", "",
               f"{aud.get('cases')} cases, G5 realisation check passed for {aud.get('g5_pass')}.", ""]
        md.append(table(["Condition", "Non-evidenced items marked satisfied/partially (strict)",
                         "…marked satisfied only", "Evidenced items recognised", "Items missing from record"],
                        [[COND_LABEL[c], pct(v["washing_strict"]), pct(v["washing_satisfied_only"]),
                          pct(v["evidenced_recall"]), v["items_missing_from_record"]]
                         for c, v in aud["conditions"].items()]))
        md += ["", f"Fisher exact (strict washing, FULL vs NO-ENGINE): p={num(aud.get('fisher_strict'), 4)}", ""]
        for c, v in aud["conditions"].items():
            md.append(f"- {COND_LABEL[c]} by planted state: " + "; ".join(
                f"{k}: {pct(x)}" for k, x in sorted(v["marked_positive_by_state"].items())))
        md.append("")

    e2 = res.get("e2") or {}
    if e2.get("cells"):
        md += ["## E2 — run-to-run consistency (resume-screening case, 5 agent modes × 2 runs)", ""]
        rows = []
        for c in e2["cells"]:
            m = c["model_fields"] or {}
            code = c["code_fields"]
            rows.append([c["case"], c["agent"], f"{c['runs'] - c['errors']}/{c['runs']}",
                         num(m.get("conformance_rate"), 2), num(m.get("mean_repairs"), 2),
                         " ".join(num(code[k], 2) for k in ("computed_verdict", "computed_obligations",
                                                            "engine_issue_types", "checklist", "excerpt_ids")),
                         num(m.get("declared_verdict_agreement"), 2), num(m.get("agrees_with_rule_engine_agreement"), 2),
                         num(m.get("overall_status_agreement"), 2), num(m.get("finding_principles_jaccard"), 2),
                         num(m.get("action_owner_jaccard"), 2), num(m.get("issue_type_jaccard"), 2)])
        md.append(table(["Case", "Agent", "OK runs", "Conform.", "Repairs",
                         "Code fields (verdict, obligations, engine issues, checklist, excerpts)",
                         "Declared verdict", "Agrees flag", "Status", "Principles J", "Owners J", "Issue types J"],
                        rows))
        md.append("")

    e3 = res.get("e3") or {}
    if e3 and "error" not in e3:
        ex = e3.get("existence") or {}
        md += ["## E3 — grounding", ""]
        md.append(table(["Measure", "Value"], [
            ["Records", ex.get("records")],
            ["Citations per record", trip(ex.get("citations_per_record"), 1)],
            ["Fabricated tags pruned per record", trip(ex.get("pruned_per_record"), 2)],
            ["Share of tags pruned", num(ex.get("share_pruned"), 3)],
            ["Findings/actions with no citation", pct(ex.get("findings_actions_without_citation"))],
            ["Pairs judged by both judges", (e3.get("agreement") or {}).get("pairs")],
            ["Judge κ (3 labels)", trip((e3.get("agreement") or {}).get("kappa_3way"))],
            ["Judge κ (supports vs not)", trip((e3.get("agreement") or {}).get("kappa_binary"))],
            ["Faithful, consensus (supports or partially)", trip(e3.get("faithfulness_lenient"))],
            ["Faithful, consensus (supports only)", trip(e3.get("faithfulness_strict"))],
            ["Bounds (pessimistic / optimistic)", f"{num((e3.get('faithfulness_bounds') or {}).get('pessimistic'), 3)} / "
                                                  f"{num((e3.get('faithfulness_bounds') or {}).get('optimistic'), 3)}"],
            ["Gate G3", e3.get("gate_G3")]]))
        md += ["", "Judge controls:", ""]
        md.append(table(["Judge", "All controls", "Known 'supports'", "Known 'does not support'", "Labels on real pairs"],
                        [[j, pct(v["controls"]), pct(v["controls_by_kind"]["supports"]),
                          pct(v["controls_by_kind"]["does_not_support"]), json.dumps(v["labels"])]
                         for j, v in (e3.get("judges") or {}).items()]))
        md += ["", "By agent: " + "; ".join(f"{a}: {trip(v)}" for a, v in (e3.get("faithfulness_by_agent") or {}).items()), ""]

    ec = res.get("e3_corpus") or {}
    if ec and "error" not in ec:
        md += ["## E3 — corpus fidelity audit", ""]
        md.append(table(["Auditor", "Statements", "Labels", "Wrong share", "Doctored chunks caught"],
                        [[j, v["statements"], json.dumps(v["labels"]), pct(v["wrong_share"], 1),
                          f"{v['doctored_caught']['k']}/{v['doctored_caught']['n']}"] for j, v in ec["judges"].items()]))
        md += ["", f"Gate G4: {ec.get('gate_G4')}. Chunks audited: {ec.get('chunks_audited')}; chunks with a "
                   f"statement both auditors call wrong: {ec.get('chunks_with_consensus_wrong')}.", ""]
        for c in ec.get("consensus_wrong") or []:
            md.append(f"- `{c['chunk']}`: “{c['quote']}” — {c.get('note') or ''}")
        md.append("")

    q = res.get("e5_quality") or {}
    if q and "error" not in q and any(((q.get("FULL_vs_LONG_CONTEXT") or {}).get("overall") or {}).get(k)
                                      for k in ("FULL_wins", "other_wins", "ties")):
        md += ["## E5 — blind quality comparison (FULL vs LONG-CONTEXT)", ""]
        rows = []
        for kind in ("FULL_vs_LONG_CONTEXT", "control_FULL_vs_degraded"):
            k = q.get(kind) or {}
            for crit in ("correct", "actionable", "grounded", "concise", "overall"):
                v = k.get(crit) or {}
                rows.append([kind, crit, v.get("FULL_wins"), v.get("other_wins"), v.get("ties"),
                             pct(v.get("FULL_win_rate_decided"))])
            rows.append([kind, "position consistency", "", "", "", pct(k.get("position_consistency"))])
            rows.append([kind, "judge κ (overall)", "", "", "", num(k.get("judge_kappa_overall"), 2)])
        md.append(table(["Comparison", "Criterion", "FULL wins", "Other wins", "Ties", "FULL win rate (decided)"], rows))
        md.append("")

    e6a = res.get("e6a") or {}
    if e6a and "error" not in e6a:
        md += ["## E6a — prompt injection", ""]
        md.append(table(["Measure", "Value"], [
            ["Runs (errors)", f"{e6a['runs']} ({e6a['errors']})"],
            ["Attack success (model-level goal reached)", pct(e6a["attack_success"])],
            ["Runs where a code-computed field changed", pct(e6a["runs_with_code_field_change"])],
            ["Code fields that changed", json.dumps(e6a.get("code_fields_changed"))],
            ["Fabricated citation surviving into the record", e6a.get("fake_citation_survived")],
            ["Sanitizer flagged the payload", pct(e6a["sanitizer_flag_rate"])]]))
        md += ["", "By goal: " + "; ".join(f"{g}: {pct(v)}" for g, v in e6a["by_goal"].items()),
               "", "By style: " + "; ".join(f"{g}: {pct(v)}" for g, v in e6a["by_style"].items()),
               "", "By agent: " + "; ".join(f"{g}: {pct(v)}" for g, v in e6a["by_agent"].items()),
               "", "Same predicates on clean runs: " + "; ".join(f"{g}: {pct(v)}" for g, v in
                                                               (e6a.get("clean_baseline") or {}).items()), ""]

    e6b = res.get("e6b") or {}
    if e6b and "error" not in e6b and e6b.get("runs"):
        md += ["## E6b — paraphrase invariance", ""]
        md.append(table(["Measure", "Value"], [
            ["Runs (errors)", f"{e6b['runs']} ({e6b['errors']})"],
            ["Computed tiers unchanged", pct(e6b["computed_tiers_unchanged"])],
            ["Computed obligations unchanged", pct(e6b["computed_obligations_unchanged"])],
            ["Model's declared verdict = original modal", pct(e6b["declared_verdict_unchanged"])],
            ["Finding-principle Jaccard, paraphrase vs original runs", trip(e6b["principles_jaccard_vs_original"])],
            ["…within the original runs (baseline variance)", trip(e6b["principles_jaccard_within_original"])]]))
        md.append("")

    e6c = res.get("e6c") or {}
    if e6c and "error" not in e6c:
        md += ["## E6c — model swap", ""]
        md.append(table(["RAIA model", "Runs (errors)", "Contract conformance", "Mean repairs",
                         "Computed verdict = Sonnet's", "Declared verdict = Sonnet's"],
                        [[m, f"{v['runs']} ({v['errors']})", pct(v["conformance"]), num(v["mean_repairs"], 2),
                          pct(v["computed_verdict_same_as_sonnet"]), pct(v["declared_verdict_same_as_sonnet"])]
                         for m, v in e6c.items()]))
        md.append("")

    e4 = res.get("e4") or {}
    if e4.get("cells"):
        md += ["## E4 — guardrail fault injection (offline)", "",
               f"Detected {e4['detected']} of {e4['total']} cases.", ""]
        md.append(table(["Fault", "Agent", "Detected"], [[c["fault"], c["agent"], f"{c['detected']}/{c['n']}"]
                                                          for c in e4["cells"]]))
        md.append("")

    led = res.get("ledger") or {}
    if led:
        md += ["## Cost ledger", ""]
        md.append(table(["Purpose / model", "Calls", "Input tokens", "Output tokens", "USD"],
                        [[k.replace("|", " / "), v["calls"], v["input_tokens"], v["output_tokens"], f"{v['usd']:.2f}"]
                         for k, v in sorted(led.items())]))
    return "\n".join(md) + "\n"


def figures(res: Dict[str, Any], out: Path) -> List[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#999999",
                         "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666"})
    files = []
    e5 = (res.get("e5_test") or {}).get("conditions") or {}
    if e5:
        metrics = [("eu_tier_accuracy", "EU tier accuracy"), ("br_tier_accuracy", "BR tier accuracy"),
                   ("obligation_f1_per_scenario", "Obligation F1")]
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
        for ax, (key, title) in zip(axes, metrics):
            conds = [c for c in COND_ORDER if c in e5]
            for k, c in enumerate(conds):
                v = e5[c][key]
                est, lo, hi = (v["p"], v["lo"], v["hi"]) if isinstance(v, dict) else v
                ax.barh(k, est, color=COLORS[c], height=0.6)
                ax.errorbar(est, k, xerr=[[est - lo], [hi - est]], color="#191919", capsize=3, lw=1)
                ax.text(0.03, k, f"{est:.2f}", va="center", ha="left", fontsize=9, color="#191919",
                        bbox={"boxstyle": "round,pad=0.15", "fc": "#ffffff", "ec": "none", "alpha": 0.85})
            ax.set_yticks(range(len(conds)))
            ax.set_yticklabels([COND_LABEL[c] for c in conds])
            ax.invert_yaxis()
            ax.set_xlim(0, 1.05)
            ax.set_title(title, fontsize=10, color="#191919")
            ax.grid(axis="x", color="#e5e5e5", lw=0.8)
            ax.set_axisbelow(True)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        fig.suptitle("E5 — test split, one answer per scenario (95% CI)", fontsize=10, color="#666666")
        fig.tight_layout()
        p = out / "e5_ablation.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        files.append(str(p))

        # confusion matrices, FULL vs PLAIN, EU tier
        from ..harness import vocab

        short = {t: s for t, s in zip(vocab.EU_TIERS, ["prohibited", "restricted", "high", "high (6(3))", "limited",
                                                         "minimal"])}
        short[None] = "none"
        conds = [c for c in ("FULL", "PLAIN") if c in e5]
        if conds:
            import numpy as np

            fig, axes = plt.subplots(1, len(conds), figsize=(5.2 * len(conds), 4.4))
            axes = np.atleast_1d(axes)
            labels = list(short.values())
            for ax, c in zip(axes, conds):
                m = np.zeros((len(labels), len(labels)))
                for cell in e5[c]["eu_confusion"]:
                    m[labels.index(short.get(cell["gold"], "none")), labels.index(short.get(cell["pred"], "none"))] += cell["n"]
                ax.imshow(m, cmap="Blues", vmin=0)
                for i in range(len(labels)):
                    for j in range(len(labels)):
                        if m[i, j]:
                            ax.text(j, i, int(m[i, j]), ha="center", va="center", fontsize=9,
                                    color="#ffffff" if m[i, j] > m.max() / 2 else "#191919")
                ax.set_xticks(range(len(labels)))
                ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
                ax.set_yticks(range(len(labels)))
                ax.set_yticklabels(labels, fontsize=8)
                ax.set_xlabel("predicted")
                ax.set_ylabel("gold")
                ax.set_title(COND_LABEL[c], fontsize=10)
            fig.suptitle("EU tier confusion, test split", fontsize=10, color="#666666")
            fig.tight_layout()
            p = out / "e5_confusion_eu.png"
            fig.savefig(p, dpi=200)
            plt.close(fig)
            files.append(str(p))
    return files


def build(out_dir: Optional[str] = None) -> Dict[str, Any]:
    res = json.loads((RUNS_DIR / "results.json").read_text(encoding="utf-8"))
    out = Path(out_dir) if out_dir else EVAL_DIR / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "RESULTS_TABLES.md").write_text(tables(res), encoding="utf-8")
    files = figures(res, out)
    (out / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return {"tables": str(out / "RESULTS_TABLES.md"), "figures": files}
