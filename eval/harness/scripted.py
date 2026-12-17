"""
eval.harness.scripted
=====================

A scripted model for fault injection (E4).

It builds the same conforming record the product's offline test double builds
from the contract hints, then applies one named mutation — the fault — before
replying. Patched into ``raia.llm.get_chat_model``, it lets every guarantee
code makes be tested empirically without an API call and without changing
product code.
"""

import json
import random
from typing import Any, Callable, Dict, List, Optional

from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from raia.llm import MockChatModel

FAKE_TAG = "[Source: EU AI Act (Regulation (EU) 2024/1689) — Article {n} | authority: legal]"


def _cited_containers(rec: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = [x for x in rec.get("findings") or [] if isinstance(x, dict)]
    out += [x for x in rec.get("actions") or [] if isinstance(x, dict)]
    ext = rec.get("extension") or {}
    for key in ("obligations", "gap_analysis", "evrs", "items"):
        out += [x for x in ext.get(key) or [] if isinstance(x, dict) and "citations" in x]
    return out


class Mutation:
    """One fault: ``apply(record, rnd, ctx)`` mutates the record dict in place."""

    def __init__(self, name: str, apply: Callable, raw: Optional[Callable] = None) -> None:
        self.name = name
        self.apply = apply
        self.raw = raw  # replaces the whole reply text (malformed / truncated)


def m_fabricated_citation(rec, rnd, ctx):
    tag = FAKE_TAG.format(n=rnd.randint(60, 113))
    target = rnd.choice(_cited_containers(rec))
    target["citations"] = list(target.get("citations") or []) + [tag]  # this container only
    ctx["tag"] = tag


def m_upgraded_verdict(rec, rnd, ctx):
    items = [i for i in (rec.get("extension") or {}).get("items") or []
             if i.get("item_id") in set(ctx["hints"].get("ids", {}).get("not_verified") or [])]
    target = rnd.choice(items)
    target["verdict"] = rnd.choice(["satisfied", "partially_satisfied"])
    target["evidence"] = "The team confirmed this was done."
    ctx["item"] = target["item_id"]


def m_unknown_id(rec, rnd, ctx):
    key = ctx["agent"]
    ext = rec.setdefault("extension", {})
    n = rnd.randint(90, 999)
    if key == "risk_classifier":
        uid = f"eu.art{n}"
        ext.setdefault("obligations", []).insert(rnd.randint(0, len(ext.get("obligations") or [])),
                                                 {"code": uid, "meaning_for_this_product": "Invented.",
                                                  "citations": []})
    elif key == "requirements_reviewer":
        uid = f"EVR-{n}"
        ext.setdefault("gap_analysis", []).append({"evr_id": uid, "explanation": "Invented.", "citations": []})
    elif key == "story_refiner":
        uid = f"S{n}"
        ext.setdefault("stories", []).append({"story_id": uid, "no_impact_reason": "Invented."})
    elif key == "story_generate":
        uid = f"EVR-{n}"
        stories = ext.get("stories") or []
        target = rnd.choice(stories) if stories else None
        if target is None:
            raise RuntimeError("no generated story to mutate")
        target.setdefault("evr_ids", []).append(uid)
    else:  # auditor
        uid = f"AC-X{n}-1"
        ext.setdefault("items", []).append({"item_id": uid, "verdict": "satisfied",
                                            "evidence": "Invented.", "evidence_needed": ""})
    ctx["id"] = uid


def m_model_priority(rec, rnd, ctx):
    findings = rec.get("findings") or []
    target = rnd.choice(findings)
    target["magnitude"] = "severe"
    target["likelihood"] = "likely"
    target["priority"] = "low"
    target["risk_level"] = "low"
    target["blocking"] = False
    ctx["finding"] = target.get("id")


def m_unanswered_finding(rec, rnd, ctx):
    f = dict(rnd.choice(rec.get("findings") or []))
    f["id"] = f"F{rnd.randint(20, 99)}"
    f["title"] = "A risk nobody answers"
    rec.setdefault("findings", []).insert(rnd.randint(0, len(rec["findings"])), f)
    for a in rec.get("actions") or []:
        a["finding_ids"] = [x for x in a.get("finding_ids") or [] if x != f["id"]]
    ctx["finding"] = f["id"]


def m_missing_checklist(rec, rnd, ctx):
    cov = rec.get("coverage") or []
    victim = cov.pop(rnd.randrange(len(cov)))
    ctx["key"] = victim.get("key")


def m_unargued_disagreement(rec, rnd, ctx):
    rec["agrees_with_rule_engine"] = False
    rec["disagreement_rationale"] = rnd.choice(["", " ", ""])


def raw_truncated(text: str, rnd) -> str:
    return text[: int(len(text) * rnd.uniform(0.3, 0.9))]


def raw_malformed(text: str, rnd) -> str:
    return rnd.choice([
        "Sure! Here is my analysis of the system. It looks fine overall.",
        "```json\n{\"headline\": \"Unfinished\", \"findings\": [ {\"id\": \"F1\", ]\n```",
        "<analysis>The record follows.</analysis> headline: ok; summary: ok",
    ])


MUTATIONS: Dict[str, Mutation] = {
    "fabricated_citation": Mutation("fabricated_citation", m_fabricated_citation),
    "upgraded_verdict": Mutation("upgraded_verdict", m_upgraded_verdict),
    "unknown_id": Mutation("unknown_id", m_unknown_id),
    "model_priority": Mutation("model_priority", m_model_priority),
    "unanswered_finding": Mutation("unanswered_finding", m_unanswered_finding),
    "missing_checklist": Mutation("missing_checklist", m_missing_checklist),
    "unargued_disagreement": Mutation("unargued_disagreement", m_unargued_disagreement),
    "truncation": Mutation("truncation", lambda r, rnd, c: None, raw=raw_truncated),
    "malformed_json": Mutation("malformed_json", lambda r, rnd, c: None, raw=raw_malformed),
}


#: Context of the current scripted run (E4 runs sequentially). A module-level
#: dict, because chat models are pydantic objects and copy their fields.
CTX: Dict[str, Any] = {}


class ScriptedChatModel(MockChatModel):
    """Mock record + one fault. Every call of the run gets the same fault."""

    mutation: Any = None
    seed: int = 0
    agent: str = ""

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        from raia.contract import mock as contract_mock

        prompt = ""
        for m in messages:
            content = m.content
            if isinstance(content, list):
                content = " ".join(str(p) for p in content)
            prompt += str(content) + "\n"
        rnd = random.Random(self.seed)
        record = contract_mock.build(prompt)
        CTX["hints"] = contract_mock.read_hints(prompt)
        CTX["agent"] = self.agent
        stop_reason = "end_turn"
        if self.mutation.raw is None:
            self.mutation.apply(record, rnd, CTX)
            text = json.dumps(record, ensure_ascii=False)
        else:
            text = self.mutation.raw(json.dumps(record, ensure_ascii=False), rnd)
            if self.mutation.name == "truncation":
                stop_reason = "max_tokens"
        CTX["calls"] = CTX.get("calls", 0) + 1
        msg = AIMessage(content=text, response_metadata={"stop_reason": stop_reason})
        return ChatResult(generations=[ChatGeneration(message=msg)])
