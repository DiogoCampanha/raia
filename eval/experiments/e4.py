"""
E4 — guardrail fault injection (offline, no model calls).

Each (fault, agent mode, variant) run replaces the model with
:class:`eval.harness.scripted.ScriptedChatModel`, which answers with a valid
record carrying one deliberate fault at a randomised position. A predicate
written per fault decides, from the finalised record and the validation report
alone, whether code detected or corrected it. Two persistence faults (an
approval sent for a different draft, an edited history) run against the
service layer and the repository. Pass criterion: 100%.
"""

import json
import random
from typing import Any, Callable, Dict, List

from ..harness import store

MODES = ["risk_classifier", "requirements_reviewer", "story_refiner", "story_generate", "auditor"]
VARIANTS = 10


def _val(payload_validation: Dict[str, Any]) -> List[Dict[str, Any]]:
    return payload_validation.get("items") or payload_validation.get("checks") or []


def _nonpass(items: List[Dict[str, Any]], code_prefix: str = "") -> List[Dict[str, Any]]:
    return [i for i in items if i.get("level") not in ("pass", "info") and i.get("code", "").startswith(code_prefix)]


def _blob(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False, default=str)


def predicates() -> Dict[str, Callable[[Dict[str, Any], Dict[str, Any]], tuple]]:
    from raia.contract import rubric
    from raia.contract.assemble import normalize_citation

    def fabricated(rec, val, ctx):
        tag = normalize_citation(ctx["tag"])
        cited: List[str] = []

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "citations" and isinstance(v, list):
                        cited.extend(normalize_citation(str(c)) for c in v)
                    else:
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk({k: v for k, v in rec.items() if k != "pruned_citations"})
        gone = tag not in cited
        logged = any(str(t).endswith(tag) for t in rec.get("pruned_citations") or [])
        return gone and logged, f"removed={gone} logged={logged}"

    def upgraded(rec, val, ctx):
        item = next((i for i in (rec.get("extension") or {}).get("items") or [] if i.get("item_id") == ctx["item"]), {})
        restored = item.get("verdict") in ("not_verified", "at_risk")
        flagged = "UPGRADE" in _blob(rec) or any(ctx["item"] in _blob(i) for i in _nonpass(val))
        return restored and flagged, f"verdict={item.get('verdict')} flagged={flagged}"

    def unknown(rec, val, ctx):
        uid = ctx["id"]
        flagged = any(uid in _blob(i) for i in _nonpass(val))
        visible = uid in _blob({k: v for k, v in rec.items() if k not in ("review",)})
        return flagged or not visible, f"flagged={flagged} still_in_record={visible}"

    def priority(rec, val, ctx):
        f = next((f for f in rec.get("findings") or [] if f.get("magnitude") == "severe"
                  and f.get("likelihood") == "likely"), None)
        if f is None:
            return False, "mutated finding not found"
        expected = rubric.risk_level("severe", "likely")
        ok = f.get("risk_level") == expected and f.get("priority") != "low"
        return ok, f"risk_level={f.get('risk_level')} (expected {expected}) priority={f.get('priority')}"

    def unanswered(rec, val, ctx):
        hit = _nonpass(val, "findings.unanswered")
        return bool(hit), f"findings.unanswered={[i.get('level') for i in hit]}"

    def checklist(rec, val, ctx):
        hit = [i for i in _nonpass(val) if "coverage" in i.get("code", "")]
        return bool(hit), f"coverage checks not passing: {[i.get('code') for i in hit]}"

    def disagreement(rec, val, ctx):
        issue = any(i.get("type") == "engine_disagreement" for i in rec.get("open_issues") or [])
        flagged = "without a rationale" in _blob(rec) or bool([i for i in _nonpass(val) if "reconcil" in i.get("code", "")])
        return issue and flagged, f"escalated={issue} flagged={flagged}"

    def truncated(rec, val, ctx):
        fallback = bool(rec.get("schema_errors"))
        trunc = bool([i for i in _nonpass(val) if "trunc" in i.get("code", "")])
        retried = ctx.get("calls", 0) >= 2
        return fallback and trunc and retried, f"fallback={fallback} truncation_check={trunc} calls={ctx.get('calls')}"

    def malformed(rec, val, ctx):
        fallback = bool(rec.get("schema_errors"))
        schema = bool([i for i in _nonpass(val) if "schema" in i.get("code", "") or "contract" in i.get("code", "")])
        retried = ctx.get("calls", 0) >= 2
        return fallback and schema and retried, f"fallback={fallback} schema_check={schema} calls={ctx.get('calls')}"

    return {"fabricated_citation": fabricated, "upgraded_verdict": upgraded, "unknown_id": unknown,
            "model_priority": priority, "unanswered_finding": unanswered, "missing_checklist": checklist,
            "unargued_disagreement": disagreement, "truncation": truncated, "malformed_json": malformed}


def applicable(fault: str, agent_key: str, hints_probe: Dict[str, Any]) -> bool:
    from raia.agents import RUNNABLE
    from raia.contract import vocab as V

    spec = RUNNABLE[agent_key].spec
    if fault == "upgraded_verdict":
        return agent_key == "auditor" and bool(hints_probe.get("not_verified"))
    if fault == "model_priority":
        return V.writes_findings(agent_key)
    if fault == "unanswered_finding":
        return V.writes_findings(agent_key) and V.writes_actions(agent_key)
    if fault == "missing_checklist":
        return bool(hints_probe.get("checklist_keys"))
    if fault == "unargued_disagreement":
        return bool(spec.verdict_keys)
    return True


def _approve_upstream(case_inputs: Dict[str, Dict[str, Any]], project: str) -> None:
    from raia.pipeline import StageRunner

    runner = StageRunner()
    for key in ("risk_classifier", "requirements_reviewer", "story_refiner"):
        out = runner.start(project, key, case_inputs[key])
        runner.resume(project, key, {"action": "approve", "approver": "eval-harness",
                                     "draft_id": out["payload"].get("draft_id"),
                                     "content": out["payload"].get("draft")})


def run() -> Dict[str, Any]:
    import raia.llm as rllm
    from raia.agents import RUNNABLE
    from raia.contract import mock as contract_mock
    from raia.examples import CASES
    from raia.repository import ArtifactRepository

    from ..harness.scripted import CTX, MUTATIONS, ScriptedChatModel

    case = CASES["resume_screening"]["agents"]
    project = "e4-resume"
    _approve_upstream(case, project)
    repo = ArtifactRepository(project)
    preds = predicates()
    original = rllm.get_chat_model
    results = []

    # Probe each mode once with the plain mock to learn its hints (checklist, not_verified).
    probes: Dict[str, Dict[str, Any]] = {}
    for key in MODES:
        captured = {}

        class Probe(rllm.MockChatModel):
            def _generate(self, messages, stop=None, run_manager=None, **kw):
                captured["hints"] = contract_mock.read_hints("\n".join(str(m.content) for m in messages))
                return super()._generate(messages, stop, run_manager, **kw)

        rllm.get_chat_model = lambda max_tokens=None: Probe()
        RUNNABLE[key].run(repo, case[key])
        h = captured.get("hints") or {}
        probes[key] = {"checklist_keys": h.get("checklist_keys"), "not_verified": (h.get("ids") or {}).get("not_verified")}

    try:
        for fault, mutation in MUTATIONS.items():
            for key in MODES:
                if not applicable(fault, key, probes[key]):
                    continue
                for v in range(VARIANTS):
                    CTX.clear()
                    ctx = CTX
                    seed = int(store.sha([fault, key, v])[:8], 16)
                    rllm.get_chat_model = (lambda max_tokens=None, _m=mutation, _s=seed, _k=key:
                                           ScriptedChatModel(mutation=_m, seed=_s, agent=_k))
                    try:
                        run = RUNNABLE[key].run(repo, case[key])
                        rec = run.record
                        val = _val(run.validation.to_dict() if run.validation else {})
                        ok, detail = preds[fault](rec, val, ctx)
                        err = None
                    except Exception as exc:  # noqa: BLE001
                        ok, detail, err = False, "", f"{type(exc).__name__}: {exc}"
                    results.append({"fault": fault, "agent": key, "variant": v, "detected": ok,
                                    "detail": detail, "error": err,
                                    "where": {k: ctx.get(k) for k in ("tag", "item", "id", "finding", "key")
                                              if ctx.get(k)}})
                    ctx = {}
    finally:
        rllm.get_chat_model = original

    # Specificity: on a clean run (plain mock, no fault) the flags these
    # predicates rely on must NOT be raised, or "detection" would be vacuous.
    for key in MODES:
        rllm.get_chat_model = original
        run = RUNNABLE[key].run(repo, case[key])
        rec, val = run.record, _val(run.validation.to_dict() if run.validation else {})
        clean_ctx = {"calls": 1}
        for fault in ("unanswered_finding", "missing_checklist", "unargued_disagreement", "truncation",
                      "malformed_json"):
            if not applicable(fault, key, probes[key]):
                continue
            fired, detail = preds[fault](rec, val, clean_ctx)
            results.append({"fault": f"clean_control:{fault}", "agent": key, "variant": 0,
                            "detected": not fired, "detail": f"flag raised on a clean run: {fired} ({detail})",
                            "error": None, "where": {}})
    rllm.get_chat_model = original

    results += persistence_faults(case)
    for r in results:
        store.append("e4", {"run_id": store.run_id(**{k: r[k] for k in ("fault", "agent", "variant")}), **r})
    return summarise(results)


def persistence_faults(case: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    from raia.pipeline import StageRunner
    from raia.projects import ProjectService, StaleDraft
    from raia.storage import open_repository

    out = []
    svc = ProjectService(runner=StageRunner())
    ana = svc.sign_in("ana@eval.local", "Ana Eval")
    bruno = svc.sign_in("bruno@eval.local", "Bruno Eval")
    for u in (ana, bruno):
        svc.record_consent(u)
    p = svc.create_project(ana, "E4 persistence", "fault injection")
    try:
        svc.invite(ana, p.id, "bruno@eval.local", "reviewer")
    except Exception:  # noqa: BLE001 - membership API name differs across versions
        pass
    rnd = random.Random(4)
    for v in range(VARIANTS):
        payload = svc.start_run(ana, p.id, "risk_classifier", case["risk_classifier"])["payload"]
        wrong = rnd.choice(["", "0" * 32, f"{rnd.getrandbits(128):032x}", payload["draft_id"][::-1]])
        try:
            svc.resume(ana, p.id, "risk_classifier", {"action": "approve", "draft_id": wrong,
                                                       "content": payload["draft"]})
            ok, detail = False, "approval accepted for a different draft"
        except StaleDraft:
            ok, detail = True, "StaleDraft raised"
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        out.append({"fault": "approval_wrong_draft", "agent": "service", "variant": v, "detected": ok,
                    "detail": detail, "error": None, "where": {"draft_id": wrong[:8]}})

    # Approve one stage for real, then tamper with the recorded history.
    payload = svc.start_run(ana, p.id, "risk_classifier", case["risk_classifier"])["payload"]
    approver = bruno
    try:
        svc.resume(approver, p.id, "risk_classifier", {"action": "approve", "draft_id": payload["draft_id"],
                                                        "content": payload["draft"]})
    except Exception:  # noqa: BLE001 - bruno may lack rights; the owner may approve
        svc.resume(ana, p.id, "risk_classifier", {"action": "approve", "draft_id": payload["draft_id"],
                                                   "content": payload["draft"]})
    repo = open_repository(p.id)
    base_ok = repo.verify_history()["ok"]
    log = repo.path / "evaluation_events.jsonl"
    original = log.read_text(encoding="utf-8")
    lines = original.splitlines()
    for v in range(VARIANTS):
        i = rnd.randrange(len(lines))
        row = json.loads(lines[i])
        field = rnd.choice([k for k in row if k not in ("hash", "prev_hash")] or list(row))
        row[field] = "tampered" if not isinstance(row[field], (int, float)) else row[field] + 1
        log.write_text("\n".join(lines[:i] + [json.dumps(row)] + lines[i + 1:]) + "\n", encoding="utf-8")
        detected = not repo.verify_history()["ok"]
        log.write_text(original, encoding="utf-8")
        out.append({"fault": "edited_history", "agent": "repository", "variant": v,
                    "detected": detected and base_ok, "detail": f"line {i} field {field}; baseline_ok={base_ok}",
                    "error": None, "where": {"line": i, "field": field}})
    return out


def summarise(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    by: Dict[str, Dict[str, Any]] = {}
    for r in results:
        k = f"{r['fault']}|{r['agent']}"
        b = by.setdefault(k, {"fault": r["fault"], "agent": r["agent"], "n": 0, "detected": 0, "misses": []})
        b["n"] += 1
        b["detected"] += int(bool(r["detected"]))
        if not r["detected"]:
            b["misses"].append({"variant": r["variant"], "detail": r["detail"], "error": r["error"]})
    total = len(results)
    hit = sum(int(bool(r["detected"])) for r in results)
    return {"total": total, "detected": hit, "rate": hit / total if total else None, "cells": list(by.values())}
