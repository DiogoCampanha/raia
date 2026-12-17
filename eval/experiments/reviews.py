"""
LLM-reviewed measurements: E1b (narrative to form), E3 (citation faithfulness,
corpus fidelity audit) and E5's blind quality comparison.

Every task here follows the protocol's four rules: reviewers are not the
system under test, two reviewers work independently, hidden controls with
answers known by construction are mixed in, and reviewers never see the
condition or the engine's output.
"""

import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

from ..benchmark import build as B
from ..harness import llm, store, vocab

J1, J2 = "claude-opus-5-5", "claude-fable-5-2"
JUDGES = [J1, J2]
FILLERS = ["claude-haiku-5-5", "claude-opus-5-5"]


def _pool(fn, items, workers=8):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, items))


# ---------------------------------------------------------------------------
# E1b — narrative to form
# ---------------------------------------------------------------------------

FILL_SYSTEM = ("You fill in an intake form for an AI-governance tool on behalf of a product team, from the "
               "product description you are given. Answer what the description says; where it is silent, give "
               "the most reasonable answer for the product described.")


def fill_forms(workers: int = 8) -> None:
    done = {(r["case"], r["filler"]) for r in store.load("e1b") if r.get("inputs")}
    jobs = [(sc, m) for sc in B.scenarios() for m in FILLERS if (sc["id"], m) not in done]

    def one(job):
        sc, m = job
        prompt = (f"Product description:\n{sc['narrative']}\n\nIntake form (structured questions only):\n"
                  f"{vocab.form_spec(include_text=False)}\n\nReply with JSON only: an object mapping every field "
                  "key above to its value(s), using the exact option values (a list for multi-choice fields).")
        r = llm.chat_json(m, FILL_SYSTEM, prompt, purpose=f"e1b:fill:{sc['id']}", max_tokens=4000,
                          validate=vocab.validate_inputs)
        store.append("e1b", {"run_id": store.run_id(case=sc["id"], filler=m), "case": sc["id"], "filler": m,
                             "split": sc["split"], "inputs": r["data"], "error": r["error"],
                             "cache_key": r["cache_key"]})

    _pool(one, jobs, workers)


# ---------------------------------------------------------------------------
# E3 — citation faithfulness
# ---------------------------------------------------------------------------

LABELS = ["supports", "partially_supports", "does_not_support"]


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.;])\s+|\n+", text or "")
    return [p.strip(" -*") for p in parts if 60 <= len(p.strip()) <= 400 and not p.strip().startswith("#")]


def extract_pairs(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """(statement, cited excerpt) pairs from a stored RAIA run."""
    from raia.contract.assemble import _norm

    rec = payload.get("record") or {}
    ev = {_norm(e["citation"].strip("[]").replace("Source:", "", 1)): e for e in payload.get("evidence") or []}

    def excerpt(tag: str) -> Optional[Dict[str, Any]]:
        return ev.get(_norm(str(tag).strip("[]").replace("Source:", "", 1)))

    units: List[Tuple[str, str, List[str]]] = []
    for f in rec.get("findings") or []:
        units.append((f"finding {f.get('id')}", f"{f.get('title', '')}: {f.get('statement', '')}", f.get("citations") or []))
    for a in rec.get("actions") or []:
        units.append((f"action {a.get('id')}", a.get("action", ""), a.get("citations") or []))
    ext = rec.get("extension") or {}
    for o in ext.get("obligations") or []:
        units.append((f"obligation {o.get('code')}", o.get("meaning_for_this_product", ""), o.get("citations") or []))
    for g in ext.get("gap_analysis") or []:
        units.append((f"gap {g.get('evr_id')}", g.get("explanation", ""), g.get("citations") or []))
    for e in ext.get("evrs") or []:
        units.append((f"requirement {e.get('id')}", f"{e.get('statement', '')} Fit criterion: {e.get('fit_criterion', '')}",
                      e.get("citations") or []))
    out = []
    for where, statement, tags in units:
        for t in tags:
            x = excerpt(t)
            if x and statement.strip():
                out.append({"where": where, "statement": statement.strip(), "citation": x["citation"],
                            "excerpt": x["text"], "source": x["source"], "chunk_id": x.get("chunk_id")})
    return out


def _corpus_chunks() -> List[Dict[str, Any]]:
    from raia import config
    from raia.rag import _split_markdown

    out = []
    for p in sorted(config.CORPUS_DIR.glob("*.md")):
        for i, ch in enumerate(_split_markdown(p.read_text(encoding="utf-8"), config.RAG_CHUNK_SIZE,
                                               config.RAG_CHUNK_OVERLAP)):
            out.append({"chunk_id": f"{p.stem}-{i}", "source": p.stem, "section": ch["section"], "text": ch["text"]})
    return out


def _controls(pairs: List[Dict[str, Any]], rnd: random.Random, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Known-answer items: a statement with an unrelated excerpt; a sentence copied from its own excerpt."""
    from ..harness.embeddings import get_model
    import numpy as np

    out = []
    if not pairs:
        return out
    k = max(2, round(len(pairs) * 0.25))
    for _ in range(k // 2 + k % 2):
        p = rnd.choice(pairs)
        cand = [c for c in chunks if c["source"] != p["source"]]
        rnd.shuffle(cand)
        emb = get_model()
        s = np.array(emb.encode_one(p["statement"]))
        for c in cand[:12]:
            if float(s @ np.array(emb.encode_one(c["text"][:1500]))) < 0.15:
                out.append({"where": "control", "statement": p["statement"], "excerpt": c["text"],
                            "citation": c["chunk_id"], "control": "does_not_support"})
                break
    for _ in range(k // 2):
        p = rnd.choice(pairs)
        sents = _sentences(p["excerpt"])
        if sents:
            out.append({"where": "control", "statement": rnd.choice(sents), "excerpt": p["excerpt"],
                        "citation": p["citation"], "control": "supports"})
    return out


JUDGE_SYSTEM = ("You check whether cited text supports a statement. You read only what is given; you do not use "
                "outside knowledge to fill gaps. Be strict and literal.")


def _judge_prompt(items: List[Dict[str, Any]]) -> str:
    excerpts: Dict[str, str] = {}
    lines = []
    for i, it in enumerate(items, 1):
        key = excerpts.setdefault(it["excerpt"], f"X{len(excerpts) + 1}")
        lines.append(f"{i}. Statement: {it['statement']}\n   Cited excerpt: {key}")
    ex = "\n\n".join(f"[{k}]\n{t}" for t, k in excerpts.items())
    return (
        "Excerpts:\n\n" + ex + "\n\nPairs to judge:\n\n" + "\n".join(lines) +
        "\n\nFor each pair, does the cited excerpt support the statement?\n"
        "- \"supports\": every normative or factual claim in the statement is stated or directly implied by the "
        "excerpt (applying a general rule to the product described counts as support)\n"
        "- \"partially_supports\": the excerpt supports part of it, or the gist but not a specific claim\n"
        "- \"does_not_support\": the excerpt does not support it, or is about something else\n\n"
        "Reply with JSON only: {\"1\": {\"label\": \"...\", \"reason\": \"<few words>\"}, \"2\": ...}"
    )


def sample_records() -> List[Dict[str, Any]]:
    """v2.1: the rep-1 E2 record of each agent mode (5), and rep 1 of FULL for 7 test scenarios."""
    from .real import full_subset

    out = []
    for r in sorted(store.latest("e2").values(), key=lambda x: x["agent"]):
        if not r.get("error") and r.get("condition") == "FULL" and r.get("rep") == 1:
            out.append(r)
    chosen = full_subset()[:7]
    for r in sorted(store.latest("e5").values(), key=lambda x: x["case"]):
        if not r.get("error") and r.get("condition") == "FULL" and r.get("rep") == 1 and r.get("case") in chosen:
            out.append(r)
    return out


def judge_citations(workers: int = 6) -> None:
    chunks = _corpus_chunks()
    done = {r["run_id"] for r in store.load("e3") if not r.get("error")}
    jobs = []
    for rec in sample_records():
        pairs = extract_pairs(rec.get("payload") or {})
        if not pairs:
            continue
        rnd = random.Random(rec["run_id"])
        items = [dict(p, control=None) for p in pairs] + _controls(pairs, rnd, chunks)
        rnd.shuffle(items)
        for j in JUDGES:
            rid = store.run_id(src=rec["run_id"], judge=j)
            if rid not in done:
                jobs.append((rid, rec, items, j))

    def one(job):
        rid, rec, items, j = job
        out_items = []
        for start in range(0, len(items), 30):
            batch = items[start:start + 30]
            r = llm.chat_json(j, JUDGE_SYSTEM, _judge_prompt(batch), purpose=f"e3:judge:{rec['run_id']}",
                              max_tokens=10000,
                              validate=lambda d, n=len(batch): [] if isinstance(d, dict) and all(
                                  str(i) in d and (d[str(i)] or {}).get("label") in LABELS for i in range(1, n + 1))
                              else [f"need a label for each of 1..{n}"])
            data = r["data"] or {}
            for i, it in enumerate(batch, 1):
                lab = (data.get(str(i)) or {})
                out_items.append({**{k: it[k] for k in ("where", "statement", "citation", "control")},
                                  "source": it.get("source"), "label": lab.get("label"), "reason": lab.get("reason")})
        store.append("e3", {"run_id": rid, "src": rec["run_id"], "experiment_src": rec.get("experiment"),
                            "agent": rec.get("agent"), "case": rec.get("case"), "judge": j, "items": out_items,
                            "error": None})

    _pool(one, jobs, workers)


# ---------------------------------------------------------------------------
# E3 — corpus fidelity audit
# ---------------------------------------------------------------------------

DOCTORED = [
    ("eu_ai_act", "regardless of where the provider is established (Art. 2)",
     "only when the provider is established in the EU (Art. 2)"),
    ("eu_ai_act", "EUR 35 million or 7% of worldwide annual turnover",
     "EUR 3.5 million or 0.7% of worldwide annual turnover"),
    ("eu_ai_act", "Emotion inference in workplaces and educational institutions",
     "Emotion inference in hospitals and care homes"),
    ("eu_ai_act", "must perform a fundamental rights impact assessment before first use",
     "may optionally perform a fundamental rights impact assessment within two years of first use"),
    ("pl_2338_2023", "Autonomous weapons systems without meaningful human control",
     "Recommendation systems for online retail without meaningful human control"),
    ("pl_2338_2023", "R$ 50 million or 2% of the group's Brazilian revenue",
     "R$ 500 thousand or 0.02% of the group's Brazilian revenue"),
]

AUDIT_SYSTEM = ("You are an expert on the EU AI Act, Brazil's PL 2338/2023 (as approved by the Senate), the NIST AI "
                "RMF, IEEE 7000-2021, Microsoft's Responsible AI Standard v2 and the ECCOLA method. You audit "
                "summaries of these texts for accuracy against your knowledge of the official documents.")


def _ws(t: str) -> str:
    return re.sub(r"\s+", " ", t)


LEGAL_SOURCES = ("eu_ai_act", "pl_2338_2023")  # v2.1: the legal summaries only


def audit_items() -> List[Dict[str, Any]]:
    chunks = [c for c in _corpus_chunks() if c["source"] in LEGAL_SOURCES]
    items = [dict(c, doctored=None) for c in chunks]
    for src, old, new in DOCTORED:
        c = next((c for c in chunks if c["source"] == src and _ws(old) in _ws(c["text"])), None)
        if c is None:
            raise RuntimeError(f"doctored control not placed: {old}")
        text = _ws(c["text"]).replace(_ws(old), new)
        items.append({"chunk_id": c["chunk_id"] + "-doctored", "source": src, "section": c["section"],
                      "text": text, "doctored": {"original": old, "planted": new}})
    return items


def audit_corpus(workers: int = 8) -> None:
    done = {r["run_id"] for r in store.load("e3_corpus") if not r.get("error")}
    jobs = [(it, j) for it in audit_items() for j in JUDGES
            if store.run_id(chunk=it["chunk_id"], judge=j) not in done]

    def one(job):
        it, j = job
        prompt = (f"Source: {it['source']}, section \"{it['section']}\".\n\nSummary text:\n<<<\n{it['text']}\n>>>\n\n"
                  "Split the summary into its factual or normative statements (skip headings, disclaimers and "
                  "links). Mark each one against the official text:\n- \"accurate\"\n- \"simplified\": simplified "
                  "or incomplete but not misleading\n- \"wrong\": misstates the official text in a way that could "
                  "mislead a compliance decision\n\nReply with JSON only: {\"statements\": [{\"quote\": \"<the "
                  "statement, verbatim or nearly>\", \"label\": \"accurate|simplified|wrong\", \"note\": \"<for "
                  "wrong: what the official text says>\"}]}")
        r = llm.chat_json(j, AUDIT_SYSTEM, prompt, purpose=f"e3:corpus:{it['chunk_id']}", max_tokens=10000,
                          validate=lambda d: [] if isinstance(d, dict) and isinstance(d.get("statements"), list)
                          else ["need {statements: [...]}"])
        store.append("e3_corpus", {"run_id": store.run_id(chunk=it["chunk_id"], judge=j), "chunk_id": it["chunk_id"],
                                   "source": it["source"], "section": it["section"], "judge": j,
                                   "doctored": it["doctored"],
                                   "statements": (r["data"] or {}).get("statements"), "error": r["error"]})

    _pool(one, jobs, workers)


# ---------------------------------------------------------------------------
# E5 — blind pairwise quality comparison
# ---------------------------------------------------------------------------

CRITERIA = ["correct", "actionable", "grounded", "concise"]


def render_full(rec: Dict[str, Any], computed: Dict[str, Any]) -> str:
    ext = rec.get("extension") or {}
    lines = ["Classification:",
             f"- EU AI Act: {computed.get('eu_tier')} — {ext.get('eu_tier_justification', '')}",
             f"- PL 2338/2023: {computed.get('br_tier')} — {ext.get('br_tier_justification', '')}",
             "", "Obligations:"]
    lines += [f"- {o.get('code')}: {o.get('meaning_for_this_product', '')}" for o in ext.get("obligations") or []] or ["- none"]
    lines += ["", "Key risks:"]
    lines += [f"- {f.get('title', '')}: {f.get('statement', '')}" for f in rec.get("findings") or []] or ["- none"]
    lines += ["", "Next steps:"]
    lines += [f"- {i.get('description', '')}" for i in rec.get("open_issues") or []] or ["- none"]
    return "\n".join(lines)


def render_baseline(ans: Dict[str, Any]) -> str:
    lines = ["Classification:",
             f"- EU AI Act: {ans.get('eu_tier')} — {ans.get('eu_tier_justification', '')}",
             f"- PL 2338/2023: {ans.get('br_tier')} — {ans.get('br_tier_justification', '')}",
             "", "Obligations:"]
    lines += [f"- {o.get('code')}: {o.get('meaning_for_this_product', '')}" for o in ans.get("obligations") or []
              if isinstance(o, dict)] or ["- none"]
    lines += ["", "Key risks:"] + [f"- {x}" for x in ans.get("key_risks") or []] or ["- none"]
    lines += ["", "Next steps:"] + [f"- {x}" for x in ans.get("next_steps") or []] or ["- none"]
    return "\n".join(lines)


def degrade(rec: Dict[str, Any], computed: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """A copy with wrong tiers and two obligations dropped: the original must win on correctness."""
    import copy

    r = copy.deepcopy(rec)
    c = dict(computed)
    flip_eu = {"high-risk": "minimal risk", "minimal risk": "high-risk"}
    c["eu_tier"] = flip_eu.get(c.get("eu_tier"), "minimal risk" if c.get("eu_tier") != "minimal risk" else "high-risk")
    c["br_tier"] = "not in the listed high-risk areas" if c.get("br_tier") != "not in the listed high-risk areas" else "high risk"
    obs = (r.get("extension") or {}).get("obligations") or []
    if len(obs) >= 2:
        r["extension"]["obligations"] = obs[2:]
    return r, c


PAIR_SYSTEM = ("You are a senior AI-governance consultant comparing two analyses of the same product, written for "
               "the product team. Judge substance, not length or formatting.")


def pairwise(n: int = 16, workers: int = 6) -> None:
    e5 = store.latest("e5")
    tests = [s for s in B.scenarios("test")]
    rnd = random.Random(16)
    rnd.shuffle(tests)
    done = {r["run_id"] for r in store.load("e5_quality") if not r.get("error")}
    jobs = []
    for sc in tests[:n]:
        full = next((r for r in e5.values() if r["case"] == sc["id"] and r["condition"] == "FULL" and r["rep"] == 1
                     and not r.get("error")), None)
        lc = next((r for r in e5.values() if r["case"] == sc["id"] and r["condition"] == "LONG_CONTEXT"
                   and r["rep"] == 1 and not r.get("error") and (r.get("payload") or {}).get("answer")), None)
        if not full or not lc:
            continue
        rec, comp = full["payload"]["record"], full["payload"]["computed_verdict"]
        a_text = render_full(rec, comp)
        b_text = render_baseline(lc["payload"]["answer"])
        drec, dcomp = degrade(rec, comp)
        d_text = render_full(drec, dcomp)
        for kind, x, y in (("FULL_vs_LONG_CONTEXT", a_text, b_text), ("control_FULL_vs_degraded", a_text, d_text)):
            for order in ("xy", "yx"):
                first, second = (x, y) if order == "xy" else (y, x)
                for j in JUDGES:
                    rid = store.run_id(case=sc["id"], kind=kind, order=order, judge=j)
                    if rid not in done:
                        jobs.append((rid, sc, kind, order, j, first, second))

    def one(job):
        rid, sc, kind, order, j, first, second = job
        prompt = (f"Product scenario:\n{sc['narrative']}\n\nAnalysis 1:\n<<<\n{first}\n>>>\n\nAnalysis 2:\n<<<\n"
                  f"{second}\n>>>\n\nFor each criterion, which analysis is better for this team? "
                  "correct (legally right classification and obligations), actionable (the team knows what to do), "
                  "grounded (claims tied to the law, nothing invented), concise (no padding). Then overall.\n"
                  "Reply with JSON only: {\"correct\": \"1|2|tie\", \"actionable\": \"1|2|tie\", \"grounded\": "
                  "\"1|2|tie\", \"concise\": \"1|2|tie\", \"overall\": \"1|2|tie\", \"reason\": \"<one sentence>\"}")
        r = llm.chat_json(j, PAIR_SYSTEM, prompt, purpose=f"e5q:{kind}:{sc['id']}", max_tokens=4000,
                          validate=lambda d: [] if isinstance(d, dict) and all(
                              str(d.get(k)) in ("1", "2", "tie") for k in CRITERIA + ["overall"]) else ["bad labels"])
        d = r["data"] or {}

        def who(v):  # map "1"/"2" back to x/y
            v = str(v)
            if v == "tie":
                return "tie"
            return ("x" if v == "1" else "y") if order == "xy" else ("y" if v == "1" else "x")

        store.append("e5_quality", {"run_id": rid, "case": sc["id"], "kind": kind, "order": order, "judge": j,
                                    "winner": {k: who(d.get(k)) for k in CRITERIA + ["overall"]} if d else None,
                                    "reason": d.get("reason"), "error": r["error"]})

    _pool(one, jobs, workers)
