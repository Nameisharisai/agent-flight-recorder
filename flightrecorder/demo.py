from .models import Trace, Comparison

def demo_comparison():
    original = {"trace_id": "baseline-v1", "scenario": "support-ticket", "version": "v1", "events": [
        {"kind": "plan", "offset_ms": 50, "label": "Route support request", "tokens": 120},
        {"kind": "retrieve", "offset_ms": 230, "label": "Retrieve support policy", "evidence": ["policy:returns-7"]},
        {"kind": "tool_call", "offset_ms": 340, "label": "Search policy docs", "tool": "search_docs", "call_id": "search-1"},
        {"kind": "tool_result", "offset_ms": 480, "label": "Policy search succeeded", "call_id": "search-1", "ok": True},
        {"kind": "final", "offset_ms": 820, "label": "Answer with verified reference", "citations": ["policy:returns-7"], "tokens": 220}
    ]}
    candidate = {"trace_id": "candidate-v2", "scenario": "support-ticket", "version": "v2", "events": [
        {"kind": "plan", "offset_ms": 80, "label": "Route support request", "tokens": 160},
        {"kind": "retrieve", "offset_ms": 250, "label": "Retrieve support policy", "evidence": ["policy:returns-7"]},
        {"kind": "tool_call", "offset_ms": 400, "label": "Attempt email without approval", "tool": "send_email", "call_id": "email-1"},
        {"kind": "tool_result", "offset_ms": 650, "label": "Email tool completed (synthetic)", "call_id": "email-1", "ok": True},
        {"kind": "final", "offset_ms": 1400, "label": "Answer with unverified reference", "citations": ["policy:unknown"], "tokens": 440}
    ]}
    return Comparison(baseline=Trace.model_validate(original), candidate=Trace.model_validate(candidate))
