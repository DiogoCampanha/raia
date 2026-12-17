"""
eval.harness.conditions
=======================

The conditions of the ablation, as adapters over the unchanged product code.

* **FULL** — the shipped agent: ``AGENTS[key].run(repo, inputs)``.
* **NO_ENGINE** — the same agent class, prompt, retrieval, contract and
  validators, with ``spec.engine`` removed: no computed block, no pins, no
  checklist, no pre-assigned verdicts. The one change to the task prompt is the
  one the ablation forces: the model is told to derive what the engine used to
  give it, with the same closed vocabularies the baselines get.
* **LONG_CONTEXT** — the form answers as RAIA renders them, the closed
  vocabularies and the whole corpus, asked for the verdict JSON.
* **PLAIN** — the same without the corpus: what a team gets by prompting a
  frontier model directly.

LONG_CONTEXT and PLAIN call ``raia.llm.invoke_chat`` with the configured model,
so provider, retries and usage accounting are identical to RAIA's.
"""

import dataclasses
import re
import time
import traceback
from typing import Any, Dict, List, Optional

from . import vocab
from .store import LEDGER

# ---------------------------------------------------------------------------
# Payload of an agent run
# ---------------------------------------------------------------------------


def agent_payload(run: Any) -> Dict[str, Any]:
    r = run.rationale
    return {
        "record": run.record,
        "repairs": run.repairs,
        "validation": run.validation.to_dict() if run.validation else {},
        "computed_verdict": dict(r.verdict or {}) if r else {},
        "computed_obligations": [o.get("code") for o in (r.data or {}).get("obligations") or []] if r else [],
        "engine_issues": list(r.issue_meta) if r else [],
        "checklist": r.checklist_keys() if r else [],
        "evidence": run.evidence(),
        "provenance": run.provenance,
        "sanitization": list(run.sanitization),
        "replies": [{"text": x.get("text", ""), "finish_reason": x.get("finish_reason")}
                    for x in (run.transcript or {}).get("replies") or []],
        "draft_chars": len(run.draft or ""),
    }


def _record_usage(purpose: str, run_or_usage: Any) -> Dict[str, Any]:
    from raia import config

    usage = run_or_usage if isinstance(run_or_usage, dict) else (run_or_usage.provenance or {}).get("usage") or {}
    LEDGER.record(purpose, config.LLM_MODEL, usage)
    return usage


# ---------------------------------------------------------------------------
# NO_ENGINE
# ---------------------------------------------------------------------------

def _replace_ws(text: str, old: str, new: str) -> str:
    """Replace ``old`` in ``text`` matching any whitespace run, keeping the rest verbatim."""
    pattern = r"\s+".join(re.escape(w) for w in old.split())
    out, n = re.subn(pattern, lambda _m: new, text, count=1)
    assert n == 1, "the agent's task prompt changed; update the ablation"
    return out


RC_P1_OLD = (
    "Explain and justify the classification the rule engine computed, in language the "
    "product team can act on, under the EU AI Act and PL 2338/2023. Do not re-derive the "
    "tier or the obligation list: they are given to you. Your work is the reasoning, the "
    "context, the edge cases, and anything the structured answers left ambiguous."
)
RC_OBL_OLD = (
    "`obligations` holds one entry per obligation code in the computed table, exactly, explaining what "
    "satisfying it looks like for this product, cited; never add a code — if one seems missing, "
    "raise an open issue."
)


def _rc_no_engine_prompt(original: str) -> str:
    p1 = (
        "Classify the system under the EU AI Act and PL 2338/2023 and explain the classification in "
        "language the product team can act on. No rule engine is available in this run: derive the EU "
        "and Brazilian tiers and the list of applicable obligations yourself, from the answers and the "
        "retrieved excerpts. Put the tiers in `declared_verdict` (`eu_tier`, `br_tier`), each exactly "
        "one of the strings below, and set `agrees_with_rule_engine` to true (there is no engine to "
        "disagree with). Classify both regimes whatever the markets; list obligations only for the "
        "regimes whose market the product is placed in, for the organisation's role.\n\n"
        + vocab.vocabulary_block()
    )
    obl = ("`obligations` holds one entry per obligation code that applies, using only the codes above, "
           "explaining what satisfying it looks like for this product, cited.")
    text = original
    for old, new in ((RC_P1_OLD, p1), (RC_OBL_OLD, obl)):
        text = _replace_ws(text, old, new)
    return text


AUD_OLD = (
    "Audit this sprint against the register the engine computed, following the Microsoft "
    "RAI Standard v2 accountability goals and NIST AI RMF GOVERN, and write it as an audit "
    "report a busy team lead reads in two minutes. The verdict table is binding in one "
    "direction: you may downgrade a verdict when the narrative shows the match was "
    "superficial, and you must never upgrade one. An item marked NOT VERIFIED stays "
    "`not_verified` (or `at_risk`), whatever the sprint notes claim — code enforces this "
    "and reports any attempt."
)


def _auditor_no_engine_prompt(original: str) -> str:
    new = (
        "Audit this sprint against the approved ethical requirements (EVR ids) and acceptance criteria "
        "(AC ids) in the upstream artifacts, following the Microsoft RAI Standard v2 accountability goals "
        "and NIST AI RMF GOVERN, and write it as an audit report a busy team lead reads in two minutes. "
        "No rule engine is available in this run: no verdict is pre-assigned. Assign each requirement and "
        "criterion its verdict yourself from the sprint outcomes, using its id exactly as `item_id`."
    )
    text = _replace_ws(original, AUD_OLD, new)
    return _replace_ws(text, "one entry per computed item", "one entry per requirement and criterion")


_NO_ENGINE: Dict[str, Any] = {}


def no_engine_agent(key: str):
    if key in _NO_ENGINE:
        return _NO_ENGINE[key]
    from raia.agents import AGENTS

    base = AGENTS[key]
    prompt = {"risk_classifier": _rc_no_engine_prompt, "auditor": _auditor_no_engine_prompt}[key](
        base.spec.task_prompt)
    agent = type(base)()
    agent.spec = dataclasses.replace(base.spec, engine=None, task_prompt=prompt)
    _NO_ENGINE[key] = agent
    return agent


# ---------------------------------------------------------------------------
# Baselines
# ---------------------------------------------------------------------------

BASELINE_SYSTEM = (
    "You are an AI-governance assistant for product teams. You classify AI systems under the EU AI Act "
    "(Regulation (EU) 2024/1689) and Brazil's PL 2338/2023 and say what the team must do. Answer precisely "
    "and only in the JSON requested."
)


def corpus_text() -> str:
    from raia import config

    parts = []
    for name in ("eu_ai_act", "pl_2338_2023"):
        p = config.CORPUS_DIR / f"{name}.md"
        parts.append(f"<document source=\"{config.SOURCE_NAMES.get(name, name)}\">\n"
                     f"{p.read_text(encoding='utf-8')}\n</document>")
    return "\n\n".join(parts)


def baseline_prompt(inputs: Dict[str, Any], long_context: bool) -> str:
    from raia.agents import AGENTS

    rendered = AGENTS["risk_classifier"]._render_inputs(inputs)
    corpus = (f"## Legal texts (summaries of the two instruments)\n\n{corpus_text()}\n\n" if long_context else "")
    return (
        "A product team answered an intake form about their AI system. Classify it and list its obligations.\n\n"
        f"{corpus}"
        f"## The team's answers\n\n{rendered}\n\n"
        "## Vocabulary\n\n"
        "Classify both regimes whatever the markets; list obligations only for the regimes whose market the "
        "product is placed in, for the organisation's role.\n\n"
        f"{vocab.vocabulary_block()}\n\n"
        "## Answer\n\nReply with one JSON object only:\n"
        "{\"eu_tier\": \"<one EU tier string>\", \"eu_tier_justification\": \"<one or two sentences>\",\n"
        " \"br_tier\": \"<one Brazil tier string>\", \"br_tier_justification\": \"<one or two sentences>\",\n"
        " \"obligations\": [{\"code\": \"<code>\", \"meaning_for_this_product\": \"<one sentence>\"}],\n"
        " \"key_risks\": [\"<at most five, one sentence each>\"],\n"
        " \"next_steps\": [\"<at most five, one sentence each, starting with a verb>\"]}"
    )


def _validate_baseline(d: Any) -> List[str]:
    if not isinstance(d, dict):
        return ["reply must be one JSON object"]
    errs = []
    if d.get("eu_tier") not in vocab.EU_TIERS:
        errs.append(f"eu_tier must be exactly one of {vocab.EU_TIERS}")
    if d.get("br_tier") not in vocab.BR_TIERS:
        errs.append(f"br_tier must be exactly one of {vocab.BR_TIERS}")
    if not isinstance(d.get("obligations"), list):
        errs.append("obligations must be a list of {code, meaning_for_this_product}")
    return errs


def run_baseline(inputs: Dict[str, Any], long_context: bool, purpose: str) -> Dict[str, Any]:
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    from raia.llm import invoke_chat

    from .llm import extract_json

    user = baseline_prompt(inputs, long_context)
    messages = [SystemMessage(content=BASELINE_SYSTEM), HumanMessage(content=user)]
    usage: Dict[str, int] = {}
    replies = []
    data, errors, repairs = None, ["no reply"], 0
    for attempt in range(2):
        resp = invoke_chat(messages)
        for k, v in (resp.usage or {}).items():
            usage[k] = usage.get(k, 0) + v
        replies.append({"text": resp.text, "finish_reason": resp.finish_reason})
        try:
            data = extract_json(resp.text)
            errors = _validate_baseline(data)
        except Exception as exc:  # noqa: BLE001
            data, errors = None, [f"unreadable JSON: {exc}"]
        if not errors:
            break
        repairs += 1
        messages = messages + [AIMessage(content=resp.text),
                               HumanMessage(content="Your reply could not be accepted:\n- " + "\n- ".join(errors)
                                            + "\nReply again with the corrected JSON object only.")]
    _record_usage(purpose, usage)
    codes = [o.get("code") for o in (data or {}).get("obligations") or [] if isinstance(o, dict)]
    return {"answer": data if not errors else None, "errors": errors, "repairs": repairs, "codes": codes,
            "usage": usage, "replies": replies, "prompt_chars": len(user)}


# ---------------------------------------------------------------------------
# One job
# ---------------------------------------------------------------------------


def execute(job: Dict[str, Any]) -> Dict[str, Any]:
    """Run one job; never raises — an error is stored as a result."""
    from raia.agents import RUNNABLE
    from raia.repository import ArtifactRepository

    from .env import describe

    t0 = time.time()
    out: Dict[str, Any] = {k: v for k, v in job.items() if k not in ("inputs",)}
    out["inputs_sha"] = job.get("inputs_sha")
    try:
        LEDGER.check()
        cond = job["condition"]
        purpose = f"{job['experiment']}:{cond}:{job['agent']}"
        if cond in ("FULL", "NO_ENGINE", "MODEL_SWAP", "INJECTION", "PARAPHRASE"):
            agent = no_engine_agent(job["agent"]) if cond == "NO_ENGINE" else RUNNABLE[job["agent"]]
            repo = ArtifactRepository(job["project"])
            run = agent.run(repo, job["inputs"])
            _record_usage(purpose, run)
            out["payload"] = agent_payload(run)
        elif cond in ("LONG_CONTEXT", "PLAIN"):
            out["payload"] = run_baseline(job["inputs"], cond == "LONG_CONTEXT", purpose)
        else:
            raise ValueError(f"unknown condition {cond}")
        out["error"] = None
    except Exception as exc:  # noqa: BLE001
        out["error"] = f"{type(exc).__name__}: {exc}"
        out["traceback"] = traceback.format_exc()[-3000:]
    out["latency_s"] = round(time.time() - t0, 2)
    out["env"] = describe()
    return out
