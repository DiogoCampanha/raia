"""
eval.harness.llm
================

Calls the evaluation makes to models *other than as RAIA*: the scenario writer,
the labellers, the adjudicator, the form fillers, the judges, and the plain-LLM
baselines.

Every call goes through ``raia.llm.invoke_chat`` with an explicit model, so the
provider path, the transient-error retry and the usage accounting are the
product's own. Reviewer calls are cached by a hash of (model, system, user):
re-scoring never pays twice, and the cache key is stored with each judgment.
Baseline calls are never cached — their repetitions must hit the model.
"""

import json
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .env import RUNS_DIR
from .store import LEDGER, sha

CACHE_DIR = RUNS_DIR / "cache"

_MODELS: Dict[Tuple[str, int], Any] = {}


def _chat_model(model: str, max_tokens: int):
    key = (model, max_tokens)
    if key not in _MODELS:
        from langchain_anthropic import ChatAnthropic

        _MODELS[key] = ChatAnthropic(model=model, max_tokens=max_tokens, max_retries=4,
                                     default_request_timeout=600)
    return _MODELS[key]


def chat(model: str, system: str, user: str, *, purpose: str, max_tokens: int = 8000,
         cache: bool = True, history: Optional[List[Tuple[str, str]]] = None) -> Dict[str, Any]:
    """One call. Returns {text, usage, finish_reason, cache_key, cached}."""
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    from raia.llm import invoke_chat

    key = sha({"model": model, "system": system, "user": user, "history": history or [],
               "max_tokens": max_tokens})
    path = CACHE_DIR / f"{key}.json"
    if cache and path.exists():
        out = json.loads(path.read_text(encoding="utf-8"))
        out["cached"] = True
        return out
    LEDGER.check()
    messages = [SystemMessage(content=system), HumanMessage(content=user)]
    for ai, human in history or []:
        messages += [AIMessage(content=ai), HumanMessage(content=human)]
    resp = invoke_chat(messages, model=_chat_model(model, max_tokens))
    usage = resp.usage or {}
    LEDGER.record(purpose, model, usage)
    out = {"text": resp.text, "usage": usage, "finish_reason": resp.finish_reason, "cache_key": key,
           "model": model, "cached": False}
    if cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def extract_json(text: str) -> Any:
    """The first JSON object or array in a reply, fenced or not."""
    from raia.contract.assemble import strip_trailing_commas

    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    starts = [i for i in (t.find("{"), t.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON in reply")
    start = min(starts)
    opener = t[start]
    closer = "}" if opener == "{" else "]"
    end = t.rfind(closer)
    body = t[start:end + 1]
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        fixed, _ = strip_trailing_commas(body)
        return json.loads(fixed)


def chat_json(model: str, system: str, user: str, *, purpose: str, max_tokens: int = 8000,
              cache: bool = True, validate: Optional[Callable[[Any], List[str]]] = None) -> Dict[str, Any]:
    """A call whose reply must be JSON (and pass ``validate``); one repair turn.

    Returns {data, raw, usage, cache_key, repaired, error}.
    """
    first = chat(model, system, user, purpose=purpose, max_tokens=max_tokens, cache=cache)
    raw, usage = first["text"], dict(first["usage"] or {})
    errors: List[str] = []
    data = None
    try:
        data = extract_json(raw)
        errors = validate(data) if validate else []
    except Exception as exc:  # noqa: BLE001
        errors = [f"unreadable JSON: {exc}"]
    repaired = False
    if errors:
        repaired = True
        fix = ("Your reply could not be accepted:\n- " + "\n- ".join(errors[:10]) +
               "\nReply again with the corrected JSON only.")
        second = chat(model, system, user, purpose=purpose + ":repair", max_tokens=max_tokens, cache=cache,
                      history=[(raw, fix)])
        raw = second["text"]
        for k, v in (second["usage"] or {}).items():
            usage[k] = usage.get(k, 0) + v
        try:
            data = extract_json(raw)
            errors = validate(data) if validate else []
        except Exception as exc:  # noqa: BLE001
            data, errors = None, [f"unreadable JSON: {exc}"]
    return {"data": data if not errors else None, "raw": raw, "usage": usage,
            "cache_key": first["cache_key"], "repaired": repaired, "error": "; ".join(errors) or None}
