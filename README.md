# Agent Flight Recorder

**Inspect AI agent regressions before they reach production.**

An offline, typed release-gate prototype for agentic applications. Compare a baseline execution trace against a candidate trace, replay the event timeline, and identify policy violations, missing evidence, failed tool calls, and cost/latency regressions. No LLM API key, live tool invocation, or paid service is required.

[![CI](https://github.com/Nameisharisai/agent-flight-recorder/actions/workflows/ci.yml/badge.svg)](https://github.com/Nameisharisai/agent-flight-recorder/actions/workflows/ci.yml) ![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009485?logo=fastapi&logoColor=white) ![Pydantic](https://img.shields.io/badge/Pydantic-v2-e92063) ![SQLite](https://img.shields.io/badge/SQLite-persistence-003b57)

## The problem

A benchmark score can improve while an agent starts calling a sensitive tool without approval, cites a document it never retrieved, or exceeds a latency budget. A release review needs to see those execution-level differences, not just an aggregate score.

```mermaid
flowchart LR
    B[Baseline trace] --> V[Typed trace validation]
    C[Candidate trace] --> V
    V --> E[Deterministic evaluator]
    P[Release policy] --> E
    E --> G{Release gate}
    G -->|Pass| R[Release report]
    G -->|Block or unbaselined| H[Inspect timeline and findings]
    V --> S[(SQLite trace archive)]
```

## Quick start

```bash
git clone https://github.com/Nameisharisai/agent-flight-recorder.git
cd agent-flight-recorder
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install ".[dev]"
uvicorn flightrecorder.api:create_app --factory --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The synthetic support scenario intentionally blocks a release: the candidate lacks approval for a protected tool, cites an unobserved evidence ID, and exceeds the allowed token and latency regression. Try correcting its JSON in the dashboard and evaluating again. FastAPI's interactive API docs are at `/docs`.

The CLI prints the same deterministic report and returns a nonzero exit code when the release is blocked:

```bash
python -m flightrecorder
python -m flightrecorder --input comparison.json
python -m unittest discover -s tests -v
```

Exit codes: 0 = PASS; 1 = BLOCK or UNBASELINED; 2 = invalid input. The synthetic demo should exit 1.

## Architecture

| Layer | Role |
| --- | --- |
| Pydantic v2 | Bounded, validated event and policy contracts |
| FastAPI | Trace ingestion, comparison, archive and OpenAPI |
| Python evaluator | Offline deterministic gate with event-indexed findings |
| SQLite | Persistent local archive, parameterized queries |
| Browser dashboard | Side-by-side timelines, gate, regression metrics, JSON import/edit |
| Docker / GitHub Actions | Reproducible packaging and automated Python-version test matrix |

### Trace contract

A comparison contains `baseline`, `candidate`, and optional `policy`. Traces must share a scenario, declare a version and ID, and contain chronologically ordered events with millisecond offsets. Use `GET /api/demo` to obtain a complete runnable comparison template.

The contract supports `plan`, `retrieve`, `approval`, `tool_call`, `tool_result`, `final`, and `error`. A protected tool call requires a prior matching `call_id` and tool-name approval; the evaluator never executes the call. Citation checks verify a reference was recorded in an earlier retrieval event, not whether the underlying claim is true. The policy accounts for token totals, final offset and percentage regression relative to a passing baseline. A failed baseline makes the comparison UNBASELINED.

### API

| Method | Path |
| --- | --- |
| GET | /api/demo |
| POST | /api/compare |
| POST | /api/traces |
| GET | /api/traces |
| GET | /api/traces/{trace_id} |
| GET | /api/health |

### Docker

```bash
docker build -t agent-flight-recorder .
docker run --rm -p 127.0.0.1:8000:8000 -v flight-data:/data agent-flight-recorder
```

## Limits and next steps

This is a local developer tool, not a production security boundary: imported trace approval records and evidence IDs are not authenticated. Do not put secrets, private prompts, tool payloads, or customer data into sample traces. The server has no authentication or multi-tenant isolation; keep it on localhost. Future work includes signed trace provenance, OpenTelemetry GenAI span adapters, framework exporters, and deployment with authentication.

Implementation and documentation prepared with AI assistance. The [initial GitHub Actions run](https://github.com/Nameisharisai/agent-flight-recorder/actions/runs/52529237402) passed the test suite and intentional demo-block check on Python 3.11, 3.12, and 3.13. Local browser and Docker smoke tests were not performed.
