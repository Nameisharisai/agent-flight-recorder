import sqlite3
from contextlib import closing
from pathlib import Path
from .models import Trace

class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS traces (id TEXT PRIMARY KEY, scenario TEXT NOT NULL, version TEXT NOT NULL, payload TEXT NOT NULL)")
            db.commit()

    def save(self, trace: Trace):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("INSERT INTO traces VALUES (?, ?, ?, ?)", (trace.trace_id, trace.scenario, trace.version, trace.model_dump_json()))
            db.commit()

    def get(self, trace_id: str):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT payload FROM traces WHERE id = ?", (trace_id,)).fetchone()
        return Trace.model_validate_json(row[0]) if row else None

    def list(self):
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("SELECT id, scenario, version FROM traces ORDER BY rowid DESC LIMIT 100").fetchall()
        return [{"trace_id": r[0], "scenario": r[1], "version": r[2]} for r in rows]
