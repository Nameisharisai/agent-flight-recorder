import os
import sqlite3
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from .models import Comparison, Policy, Trace
from .evaluator import compare, evaluate
from .demo import demo_comparison
from .store import Store

STATIC = Path(__file__).parent / "static"

def create_app(db_path=None):
    store = Store(db_path or os.getenv("FLIGHT_DB", "flightrecorder.sqlite"))
    app = FastAPI(title="Agent Flight Recorder", version="0.1.0")
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/", response_class=HTMLResponse)
    def dashboard():
        return (STATIC / "index.html").read_text(encoding="utf-8")

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/demo")
    def demo():
        return demo_comparison()

    @app.post("/api/compare")
    def comparison(payload: Comparison):
        return compare(payload.baseline, payload.candidate, payload.policy)

    @app.post("/api/traces", status_code=201)
    def record(trace: Trace):
        try:
            store.save(trace)
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Trace ID already exists")
        return evaluate(trace, Policy())

    @app.get("/api/traces")
    def list_traces():
        return store.list()

    @app.get("/api/traces/{trace_id}")
    def get_trace(trace_id: str):
        trace = store.get(trace_id)
        if trace is None:
            raise HTTPException(404, "Trace not found")
        return trace

    return app
