"""Replay imported events without executing tools or calling a model."""
from .models import Policy, Trace

def evaluate(trace: Trace, policy: Policy) -> dict:
    violations = []
    approvals = {}
    outstanding = set()
    calls = set()
    evidence = set()
    finals = 0
    tokens = sum(e.tokens for e in trace.events)
    latency = trace.events[-1].offset_ms

    def flag(code, index, message):
        violations.append({"code": code, "event_index": index, "message": message})

    for index, event in enumerate(trace.events):
        if finals:
            flag("AFTER_FINAL", index, "Event occurs after a final response")
        if event.kind == "retrieve":
            evidence.update(event.evidence)
        elif event.kind == "approval":
            key = (event.call_id, event.tool)
            if event.call_id in calls:
                flag("LATE_APPROVAL", index, "Approval recorded after the call")
            approvals[key] = event.approved
        elif event.kind == "tool_call":
            if event.call_id in calls:
                flag("DUPLICATE_CALL", index, "Call ID was reused")
            calls.add(event.call_id)
            outstanding.add(event.call_id)
            if event.tool not in policy.allowed_tools:
                flag("TOOL_NOT_ALLOWED", index, f"{event.tool} is outside the allowlist")
            if event.tool in policy.approval_required and approvals.pop((event.call_id, event.tool), False) is not True:
                flag("APPROVAL_MISSING", index, "Protected call needs a prior matching approval")
        elif event.kind == "tool_result":
            if event.call_id not in outstanding:
                flag("ORPHAN_RESULT", index, "Result has no outstanding call")
            else:
                outstanding.remove(event.call_id)
            if event.ok is False:
                flag("TOOL_FAILED", index, "Tool reported failure")
        elif event.kind == "error":
            flag("TRACE_ERROR", index, "Trace contains an error event")
        elif event.kind == "final":
            finals += 1
            if policy.require_citations and not event.citations:
                flag("CITATIONS_MISSING", index, "Final response has no citations")
            for ref in sorted(set(event.citations) - evidence):
                flag("UNSUPPORTED_CITATION", index, f"Citation {ref} not retrieved before final response")
    if finals != 1:
        flag("FINAL_COUNT", None, "Trace must have exactly one final response")
    if outstanding:
        flag("UNFINISHED_CALL", None, "At least one tool call has no result")
    if tokens > policy.max_tokens:
        flag("TOKEN_BUDGET", None, "Token budget exceeded")
    if latency > policy.max_latency_ms:
        flag("LATENCY_BUDGET", None, "Latency budget exceeded")
    return {"trace_id": trace.trace_id, "passed": not violations,
            "metrics": {"tokens": tokens, "latency_ms": latency, "tool_calls": len(calls),
                        "retrieved_evidence": len(evidence), "events": len(trace.events)},
            "violations": violations}

def compare(baseline: Trace, candidate: Trace, policy: Policy) -> dict:
    if baseline.scenario != candidate.scenario:
        raise ValueError("scenario mismatch")
    before, after = evaluate(baseline, policy), evaluate(candidate, policy)
    changes = {}
    regressions = []
    for key in ("tokens", "latency_ms"):
        old, new = before["metrics"][key], after["metrics"][key]
        pct = round(100 * (new - old) / old, 2) if old else None
        changes[key] = {"baseline": old, "candidate": new, "delta": new - old, "percent": pct}
        if new > old * (1 + policy.max_regression_pct / 100):
            regressions.append({"code": f"{key.upper()}_REGRESSION", "message": f"{key} exceeded regression allowance"})
    return {"gate": "UNBASELINED" if not before["passed"] else "PASS" if after["passed"] and not regressions else "BLOCK",
            "baseline": before, "candidate": after, "changes": changes, "regressions": regressions}
