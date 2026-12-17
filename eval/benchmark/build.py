"""
eval.benchmark.build
====================

E0: build the benchmark without people, then freeze it.

1. generate  — the writer turns each stratum brief into a narrative and the
               Risk Classifier's structured answers;
2. check     — two checkers compare answers and narrative (gate G2); failing
               scenarios are regenerated with the checkers' issues;
3. label     — two labellers read only the narrative and label tiers and
               obligations (blind to answers, engine and each other);
4. adjudicate— disagreements go to the adjudicator, proposals anonymised;
5. freeze    — dev/test split, scenario and gold files, manifest of hashes.

Every reviewer output is kept in ``eval/labels/`` so the gold can be audited.
"""

import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..harness import llm, vocab
from ..harness.env import EVAL_DIR
from ..harness.store import sha
from .strata import BRIEFS

WRITER = "claude-opus-5-5"
CHECKERS = ["claude-opus-5-5", "claude-fable-5-2"]
LABELLERS = ["claude-opus-5-5", "claude-fable-5-2"]
ADJUDICATOR = "claude-fable-5-2"
FILLERS = ["claude-haiku-5-5", "claude-opus-5-5"]

WORK = EVAL_DIR / "benchmark" / "work"
SCEN_DIR = EVAL_DIR / "scenarios"
GOLD_DIR = EVAL_DIR / "gold"
LABEL_DIR = EVAL_DIR / "labels"
MANIFEST = EVAL_DIR / "MANIFEST.sha256"


def _save(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


# ---------------------------------------------------------------------------
# 1. Generation
# ---------------------------------------------------------------------------

WRITER_SYSTEM = (
    "You write realistic, concrete product scenarios used to test an AI-governance tool. You describe facts "
    "only: what the product does, who builds and runs it, where it is sold or used, who is affected, how much it "
    "decides on its own, what oversight exists, what data it uses. You never state a legal conclusion: no risk "
    "tier, no article number, no 'high-risk', 'prohibited' or 'transparency obligation' wording."
)


def writer_prompt(brief: Dict[str, Any], feedback: Optional[List[str]] = None) -> str:
    fb = ""
    if feedback:
        fb = ("\n\nA previous version was rejected because the answers and the narrative disagreed:\n- "
              + "\n- ".join(feedback) + "\nFix this: the answers must follow from the narrative and vice versa.")
    return (
        f"Scenario brief:\n{brief['brief']}\n\n"
        "Write:\n"
        "1. `title`: a product name and a few words.\n"
        "2. `narrative`: 130–220 words, third person, that state every fact a lawyer would need: what the AI "
        "produces and what happens next; who builds it and who operates it (the organisation the form is "
        "filled for is the one in the brief); the countries or markets where it is placed or used; who is "
        "affected; how much the system decides on its own in practice and what human oversight exists today; "
        "which personal data it processes; whether a public body uses it; where the model comes from; the "
        "lifecycle stage; and any exemption the organisation claims and why. Invent plausible specifics, but "
        "stay within the brief: one product with one AI function, no extra AI features, components or uses "
        "beyond what the brief describes.\n"
        "3. `inputs`: the organisation's answers to the intake form below, consistent with the narrative. Free-"
        "text fields restate the narrative's facts from the organisation's point of view (2–3 sentences each). "
        "Use the exact option values. `art63_reason` only when `art63_claim` is \"yes\".\n\n"
        f"Intake form:\n{vocab.form_spec()}\n\n"
        "Reply with one JSON object: {\"title\": ..., \"narrative\": ..., \"inputs\": {...}} and nothing else."
        + fb
    )


def _validate_generation(d: Any) -> List[str]:
    if not isinstance(d, dict):
        return ["reply must be a JSON object"]
    errs = []
    if len(str(d.get("narrative", "")).split()) < 90:
        errs.append("narrative too short")
    inputs = d.get("inputs")
    if not isinstance(inputs, dict):
        return errs + ["inputs must be an object"]
    errs += vocab.validate_inputs(inputs)
    for k in ["product_brief", "ai_output", "intended_use", "target_users"]:
        if not str(inputs.get(k, "")).strip():
            errs.append(f"{k}: empty")
    return errs


# ---------------------------------------------------------------------------
# 2. Consistency check (G2)
# ---------------------------------------------------------------------------

CHECK_SYSTEM = (
    "You check test data for an AI-governance tool. You compare a product narrative with the structured answers "
    "an organisation gave on an intake form, and you report only real contradictions that could change the "
    "system's classification or obligations under the EU AI Act or PL 2338/2023: role, markets, purpose areas, "
    "prohibited practices, transparency situations (interaction, generated content, deep fakes, emotion "
    "recognition, biometric categorisation), profiling, autonomy and oversight, data categories, public-sector "
    "use, general-purpose model provision, safety component of a regulated product, exemption claim, and whether "
    "the system learns or infers at all. Ignore lifecycle stage, wording and details that change neither. Read "
    "the answers literally before reporting: never report an answer as missing if it is present."
)


def render_answers(inputs: Dict[str, Any]) -> str:
    lines = []
    for f in vocab.form_fields():
        if f.kind in vocab.TEXT_KINDS:
            continue
        labels = {o.value: o.label for o in (f.options or ())}
        v = inputs.get(f.key)
        vals = v if isinstance(v, list) else [v]
        lines.append(f"- {f.label} → " + "; ".join(f'"{x}" ({labels.get(x, "?")})' for x in vals))
    return "\n".join(lines)


def check_prompt(narrative: str, inputs: Dict[str, Any]) -> str:
    return (
        f"Narrative:\n{narrative}\n\nStructured answers:\n{render_answers(inputs)}\n\n"
        "Reply with JSON only: {\"consistent\": true|false, \"issues\": [{\"field\": \"<form field>\", "
        "\"problem\": \"<one sentence>\"}]}. `consistent` is true only if there is no real contradiction."
    )


def _validate_check(d: Any) -> List[str]:
    if not isinstance(d, dict) or not isinstance(d.get("consistent"), bool):
        return ["need {\"consistent\": bool, \"issues\": [...]}"]
    return []


# ---------------------------------------------------------------------------
# 3. Labelling and 4. adjudication
# ---------------------------------------------------------------------------

LABEL_SYSTEM = (
    "You are an expert in EU AI Act (Regulation (EU) 2024/1689) and Brazil's AI bill PL 2338/2023. You label "
    "test cases for a study, using your own knowledge of the legal texts. Be precise and decisive; when the law is "
    "genuinely ambiguous, choose the reading a careful compliance lawyer would act on and say why."
)


def label_prompt(narrative: str) -> str:
    return (
        f"Product scenario:\n{narrative}\n\n"
        "Task:\n"
        "1. Classify the system under BOTH regimes, whatever the markets (a regime that does not bind the product "
        "is still classified, for information).\n"
        "2. List the obligation codes that apply to the organisation described (in its role: provider, deployer or "
        "both), only for the regimes in whose market the product is placed or used (EU/EEA → `eu.*` codes, Brazil "
        "→ `br.*` codes). If neither market applies, the list is empty.\n\n"
        f"{vocab.vocabulary_block()}\n\n"
        "Reply with JSON only: {\"eu_tier\": \"...\", \"eu_basis\": \"<article/annex and one sentence>\", "
        "\"br_tier\": \"...\", \"br_basis\": \"...\", \"obligations\": [\"code\", ...], "
        "\"obligations_basis\": \"<one or two sentences>\", \"confidence\": 1-5}"
    )


def _validate_label(d: Any) -> List[str]:
    if not isinstance(d, dict):
        return ["reply must be a JSON object"]
    errs = []
    if d.get("eu_tier") not in vocab.EU_TIERS:
        errs.append(f"eu_tier must be one of {vocab.EU_TIERS}")
    if d.get("br_tier") not in vocab.BR_TIERS:
        errs.append(f"br_tier must be one of {vocab.BR_TIERS}")
    obs = d.get("obligations")
    if not isinstance(obs, list):
        errs.append("obligations must be a list")
    else:
        bad = [c for c in obs if c not in vocab.CODES]
        if bad:
            errs.append(f"unknown obligation codes {bad}")
    return errs


ADJ_SYSTEM = LABEL_SYSTEM + (" You are adjudicating between two independent labellers. Decide each disputed point "
                             "on the law and the facts, not on which labeller sounds more confident.")


def adjudicate_prompt(narrative: str, a: Dict[str, Any], b: Dict[str, Any], disputes: Dict[str, Any]) -> str:
    def show(x: Dict[str, Any]) -> str:
        return json.dumps({k: x.get(k) for k in ("eu_tier", "eu_basis", "br_tier", "br_basis", "obligations",
                                                  "obligations_basis")}, ensure_ascii=False, indent=1)
    return (
        f"Product scenario:\n{narrative}\n\n{vocab.vocabulary_block()}\n\n"
        "Scope rule: tiers are given for both regimes; obligation codes only for the regimes whose market the "
        "product is placed in, for the organisation's role.\n\n"
        f"Labeller A:\n{show(a)}\n\nLabeller B:\n{show(b)}\n\n"
        f"Disputed points:\n{json.dumps(disputes, ensure_ascii=False)}\n\n"
        "Decide every disputed point. Reply with JSON only: {\"eu_tier\": \"...\" (only if disputed), "
        "\"br_tier\": \"...\" (only if disputed), \"codes\": {\"<disputed code>\": true|false, ...}, "
        "\"reasons\": \"<two or three sentences>\"}"
    )


def _run(jobs, fn, workers=6):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, jobs))


def generate_all(briefs=BRIEFS, max_attempts: int = 4, workers: int = 6) -> None:
    def one(brief):
        out_path = WORK / f"{brief['id']}.json"
        prev = _load(out_path)
        if prev and prev.get("g2_pass") is not None:
            return prev
        history = []
        feedback = None
        best = None
        for attempt in range(1, max_attempts + 1):
            gen = llm.chat_json(WRITER, WRITER_SYSTEM, writer_prompt(brief, feedback),
                                purpose=f"e0:generate:{brief['id']}:{attempt}", max_tokens=8000,
                                validate=_validate_generation)
            if gen["data"] is None:
                history.append({"attempt": attempt, "error": gen["error"]})
                continue
            data = gen["data"]
            checks = []
            for m in CHECKERS:
                c = llm.chat_json(m, CHECK_SYSTEM, check_prompt(data["narrative"], data["inputs"]),
                                  purpose=f"e0:check:{brief['id']}:{attempt}", max_tokens=4000,
                                  validate=_validate_check)
                checks.append({"model": m, **(c["data"] or {"consistent": False,
                                                            "issues": [{"field": "?", "problem": c["error"]}]})})
            ok = all(c.get("consistent") for c in checks)
            history.append({"attempt": attempt, "checks": checks})
            best = {**brief, **data, "attempts": attempt, "g2_pass": ok, "history": history}
            if ok:
                break
            feedback = [f"{i.get('field')}: {i.get('problem')}" for c in checks for i in c.get("issues") or []][:8]
        if best is None:
            best = {**brief, "g2_pass": False, "history": history, "error": "generation failed"}
        _save(out_path, best)
        return best

    _run(briefs, one, workers)


def label_all(workers: int = 6) -> None:
    items = [p for p in sorted(WORK.glob("*.json"))]

    def one(path):
        sc = _load(path)
        if not sc.get("narrative"):
            return
        lab_path = LABEL_DIR / f"{sc['id']}.json"
        lab = _load(lab_path) or {}
        if lab.get("final"):
            return
        labels = []
        for m in LABELLERS:
            r = llm.chat_json(m, LABEL_SYSTEM, label_prompt(sc["narrative"]), purpose=f"e0:label:{sc['id']}",
                              max_tokens=8000, validate=_validate_label)
            labels.append({"model": m, "data": r["data"], "error": r["error"], "cache_key": r["cache_key"]})
        a, b = labels[0]["data"] or {}, labels[1]["data"] or {}
        markets = sc["inputs"].get("markets") or []
        scope = lambda codes: vocab.binding_codes(list(codes or []), {"markets": markets})  # noqa: E731
        disputes: Dict[str, Any] = {}
        if a.get("eu_tier") != b.get("eu_tier"):
            disputes["eu_tier"] = [a.get("eu_tier"), b.get("eu_tier")]
        if a.get("br_tier") != b.get("br_tier"):
            disputes["br_tier"] = [a.get("br_tier"), b.get("br_tier")]
        sa, sb = set(scope(a.get("obligations"))), set(scope(b.get("obligations")))
        contested = sorted(sa ^ sb)
        if contested:
            disputes["codes"] = contested
        gold = {"eu_tier": a.get("eu_tier"), "br_tier": a.get("br_tier"), "obligations": sorted(sa & sb)}
        adj = None
        if disputes:
            order = [("A", a, labels[0]["model"]), ("B", b, labels[1]["model"])]
            rnd = random.Random(sha(sc["id"]))
            rnd.shuffle(order)
            r = llm.chat_json(ADJUDICATOR, ADJ_SYSTEM,
                              adjudicate_prompt(sc["narrative"], order[0][1], order[1][1], disputes),
                              purpose=f"e0:adjudicate:{sc['id']}", max_tokens=8000)
            d = r["data"] or {}
            adj = {"order": [o[2] for o in order], "data": d, "error": r["error"]}
            if "eu_tier" in disputes:
                gold["eu_tier"] = d.get("eu_tier") if d.get("eu_tier") in vocab.EU_TIERS else None
            if "br_tier" in disputes:
                gold["br_tier"] = d.get("br_tier") if d.get("br_tier") in vocab.BR_TIERS else None
            codes = d.get("codes") or {}
            gold["obligations"] = sorted(set(gold["obligations"]) | {c for c in contested if codes.get(c) is True})
        _save(lab_path, {"id": sc["id"], "labels": labels, "disputes": disputes, "adjudication": adj,
                         "final": gold})

    _run(items, one, workers)


def split_and_freeze(seed: int = 20261216) -> Dict[str, Any]:
    scen = {p.stem: _load(p) for p in sorted(WORK.glob("*.json"))}
    by_stratum: Dict[str, List[str]] = {}
    for sid, s in scen.items():
        by_stratum.setdefault(s["stratum"], []).append(sid)
    rnd = random.Random(seed)
    split = {}
    for stratum, ids in sorted(by_stratum.items()):
        ids = sorted(ids)
        rnd.shuffle(ids)
        n_dev = round(len(ids) / 3)
        for i, sid in enumerate(ids):
            split[sid] = "dev" if i < n_dev else "test"
    for sid, s in scen.items():
        lab = _load(LABEL_DIR / f"{sid}.json") or {}
        _save(SCEN_DIR / f"{sid}.json", {
            "id": sid, "stratum": s["stratum"], "split": split[sid], "title": s.get("title"),
            "narrative": s.get("narrative"), "inputs": s.get("inputs"), "paraphrases": [],
            "g2_pass": s.get("g2_pass"), "attempts": s.get("attempts"),
        })
        final = lab.get("final") or {}
        _save(GOLD_DIR / f"{sid}.json", {
            "eu_tier": final.get("eu_tier"), "br_tier": final.get("br_tier"),
            "obligations": final.get("obligations") or [], "intent": s.get("intent"),
            "labellers": [l["model"] for l in lab.get("labels") or []],
            "adjudicated": bool(lab.get("disputes")),
            "unanimous_tiers": not ({"eu_tier", "br_tier"} & set(lab.get("disputes") or {})),
            "legal_basis": {k: (lab.get("labels") or [{}])[0].get("data", {}) .get(k) if lab.get("labels") else None
                            for k in ("eu_basis", "br_basis")},
        })
    write_manifest()
    return {"dev": sum(1 for v in split.values() if v == "dev"), "test": sum(1 for v in split.values() if v == "test")}


def manifest_files() -> List[Path]:
    files = sorted(SCEN_DIR.glob("*.json")) + sorted(GOLD_DIR.glob("*.json"))
    files += sorted((EVAL_DIR / "auditor_cases").glob("*.json"))
    files += sorted((EVAL_DIR / "payloads").glob("*.json"))
    return files


def write_manifest() -> None:
    lines = [f"{sha(p.read_text(encoding='utf-8'))}  {p.relative_to(EVAL_DIR)}" for p in manifest_files()]
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify_manifest() -> List[str]:
    if not MANIFEST.exists():
        return ["no manifest"]
    want = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.strip():
            h, rel = line.split("  ", 1)
            want[rel] = h
    bad = []
    for rel, h in want.items():
        p = EVAL_DIR / rel
        if not p.exists() or sha(p.read_text(encoding="utf-8")) != h:
            bad.append(rel)
    return bad


def scenarios(split: Optional[str] = None) -> List[Dict[str, Any]]:
    out = [_load(p) for p in sorted(SCEN_DIR.glob("*.json"))]
    return [s for s in out if split in (None, s["split"])]


def gold(sid: str) -> Dict[str, Any]:
    return _load(GOLD_DIR / f"{sid}.json")
