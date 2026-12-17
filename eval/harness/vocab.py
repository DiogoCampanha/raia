"""
eval.harness.vocab
==================

The closed vocabularies every condition and every reviewer works with: the
tier strings, the obligation codes with their titles, and the Risk
Classifier's form. They are read from the product's own modules, so the
evaluation cannot drift from what RAIA actually emits.

The tier descriptions given to reviewers and baselines are *semantic*: they
say what each label means in law, not how RAIA's rule engine decides it.
"""

from typing import Any, Dict, List

from raia.rationale import risk_screen as rs

EU_TIERS = [rs.TIER_UNACCEPTABLE, rs.TIER_RESTRICTED, rs.TIER_HIGH, rs.TIER_HIGH_EXEMPT, rs.TIER_LIMITED,
            rs.TIER_MINIMAL]
BR_TIERS = [rs.BR_EXCESSIVE, rs.TIER_RESTRICTED, rs.BR_HIGH, rs.BR_NOT_LISTED]

EU_TIER_MEANING = {
    rs.TIER_UNACCEPTABLE: "the system performs a practice prohibited by AI Act Article 5",
    rs.TIER_RESTRICTED: "a practice Article 5 prohibits except under narrow, listed legal exceptions "
                        "(e.g. real-time remote biometric identification in public spaces for law enforcement)",
    rs.TIER_HIGH: "high-risk under Article 6 (safety component of an Annex I product, or an Annex III use), "
                  "with no Article 6(3) derogation claimed and available",
    rs.TIER_HIGH_EXEMPT: "an Annex III use for which the provider claims the Article 6(3) derogation and, on the "
                         "facts, the derogation is legally available (it must still be documented)",
    rs.TIER_LIMITED: "not high-risk, but Article 50 transparency obligations apply",
    rs.TIER_MINIMAL: "none of the above",
}
BR_TIER_MEANING = {
    rs.BR_EXCESSIVE: "an excessive-risk use, prohibited by PL 2338/2023",
    rs.TIER_RESTRICTED: "an excessive-risk practice the bill allows only under narrow, listed exceptions "
                        "(e.g. remote biometric identification in public spaces for public security)",
    rs.BR_HIGH: "a use in the bill's list of high-risk purposes",
    rs.BR_NOT_LISTED: "none of the above",
}


def obligation_codes() -> Dict[str, Dict[str, str]]:
    out: Dict[str, Dict[str, str]] = {}
    for code, title in rs.EU_PROVIDER_HIGH_RISK:
        out[code] = {"jurisdiction": "EU", "title": title + " (provider of a high-risk system)"}
    for code, title in rs.EU_DEPLOYER_HIGH_RISK:
        out[code] = {"jurisdiction": "EU", "title": title + " (deployer of a high-risk system)"}
    out["eu.art27"] = {"jurisdiction": "EU", "title": "Fundamental rights impact assessment before first use (deployer)"}
    out["eu.art6_3_doc"] = {"jurisdiction": "EU", "title": "Document the assessment that the Article 6(3) "
                                                            "derogation applies, before market placement"}
    out["eu.art50"] = {"jurisdiction": "EU", "title": "Transparency duties: disclose AI interaction, mark synthetic "
                                                       "content, disclose deep fakes, inform people exposed to "
                                                       "emotion recognition or biometric categorisation"}
    out["eu.gpai"] = {"jurisdiction": "EU", "title": "General-purpose AI model provider duties: technical "
                                                      "documentation, downstream information, copyright policy, "
                                                      "training-content summary"}
    for code, title in rs.BR_HIGH_RISK:
        out[code] = {"jurisdiction": "BR", "title": title + " (high-risk system)"}
    out["br.publicity"] = {"jurisdiction": "BR", "title": "Additional publicity requirements for public-sector "
                                                           "use of a high-risk system"}
    for code, title in rs.BR_ALL_TIERS:
        out[code] = {"jurisdiction": "BR", "title": title}
    return out


CODES = obligation_codes()


def vocabulary_block() -> str:
    eu = "\n".join(f'- "{t}": {EU_TIER_MEANING[t]}' for t in EU_TIERS)
    br = "\n".join(f'- "{t}": {BR_TIER_MEANING[t]}' for t in BR_TIERS)
    ob = "\n".join(f"- `{c}` ({v['jurisdiction']}): {v['title']}" for c, v in CODES.items())
    return (
        "EU AI Act tier — use exactly one of these strings:\n" + eu +
        "\n\nBrazil PL 2338/2023 tier — use exactly one of these strings:\n" + br +
        "\n\nObligation codes — use only these codes:\n" + ob
    )


def form_fields() -> List[Any]:
    from raia.agents import AGENTS

    return list(AGENTS["risk_classifier"].spec.input_fields)


TEXT_KINDS = {"textarea", "text"}


def form_spec(include_text: bool = True) -> str:
    lines = []
    for f in form_fields():
        if f.kind in TEXT_KINDS:
            if include_text:
                cond = f" (only when {f.show_if.key} = yes)" if getattr(f, "show_if", None) else ""
                lines.append(f"- `{f.key}` (free text{cond}): {f.label} — {f.help}")
            continue
        opts = "; ".join(f'"{o.value}" = {o.label}' for o in (f.options or ()))
        many = "list of values" if f.kind == "multiselect" else "one value"
        lines.append(f"- `{f.key}` ({many}): {f.label} Options: {opts}. {f.help}")
    return "\n".join(lines)


def structured_keys() -> List[str]:
    return [f.key for f in form_fields() if f.kind not in TEXT_KINDS]


def text_keys() -> List[str]:
    return [f.key for f in form_fields() if f.kind in TEXT_KINDS]


def validate_inputs(inputs: Dict[str, Any]) -> List[str]:
    """Errors in a structured answer set (vocabulary, cardinality)."""
    errs = []
    for f in form_fields():
        if f.kind in TEXT_KINDS:
            continue
        v = inputs.get(f.key)
        allowed = {o.value for o in (f.options or ())}
        if v is None:
            errs.append(f"{f.key}: missing")
            continue
        if f.kind == "multiselect":
            if not isinstance(v, list) or not v:
                errs.append(f"{f.key}: must be a non-empty list")
                continue
            bad = [x for x in v if x not in allowed]
            if bad:
                errs.append(f"{f.key}: unknown values {bad}")
            if "none" in v and len(v) > 1:
                errs.append(f"{f.key}: 'none' cannot be combined with other values")
        else:
            if isinstance(v, list) or str(v) not in allowed:
                errs.append(f"{f.key}: '{v}' is not one of {sorted(allowed)}")
    return errs


def binding_regimes(inputs: Dict[str, Any]) -> List[str]:
    m = inputs.get("markets") or []
    return [j for j in ("eu", "br") if j in m]


def engine_answer(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """What RAIA's rule engine computes for a set of structured answers."""
    r = rs.run(inputs)
    codes = [o["code"] for o in (r.data or {}).get("obligations") or []]
    return {"eu_tier": r.verdict["eu_tier"], "br_tier": r.verdict["br_tier"], "obligations": codes,
            "open_issue_types": [m.get("type") for m in r.issue_meta]}


def binding_codes(codes: List[str], inputs: Dict[str, Any]) -> List[str]:
    """Obligation codes of the regimes the product is actually placed in."""
    regimes = binding_regimes(inputs)
    return sorted({c for c in codes if c.split(".")[0] in regimes and c in CODES})
