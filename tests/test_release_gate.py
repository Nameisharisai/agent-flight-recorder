import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from pydantic import ValidationError
from flightrecorder.api import create_app
from flightrecorder.demo import demo_comparison
from flightrecorder.evaluator import compare, evaluate
from flightrecorder.models import Comparison, Policy, Trace

class GateTests(unittest.TestCase):
    def setUp(self):
        self.demo = demo_comparison()

    def test_demo_blocks(self):
        r = compare(self.demo.baseline, self.demo.candidate, self.demo.policy)
        self.assertEqual(r["gate"], "BLOCK")
        self.assertTrue(r["baseline"]["passed"])
        self.assertEqual({v["code"] for v in r["candidate"]["violations"]}, {"APPROVAL_MISSING", "UNSUPPORTED_CITATION"})
        self.assertEqual({v["code"] for v in r["regressions"]}, {"TOKENS_REGRESSION", "LATENCY_MS_REGRESSION"})

    def test_identical_candidate_passes(self):
        r = compare(self.demo.baseline, self.demo.baseline, Policy())
        self.assertEqual(r["gate"], "PASS")

    def test_invalid_baseline_cannot_pass(self):
        r = compare(self.demo.candidate, self.demo.baseline, Policy())
        self.assertEqual(r["gate"], "UNBASELINED")

    def test_prior_matching_approval_and_citation_pass(self):
        d = self.demo.candidate.model_dump()
        d["events"].insert(2, {"kind":"approval", "offset_ms":350, "label":"Approved", "call_id":"email-1", "tool":"send_email", "approved":True})
        d["events"][-1]["citations"] = ["policy:returns-7"]
        self.assertTrue(evaluate(Trace.model_validate(d), Policy())["passed"])
        d["events"][2]["call_id"] = "other"
        self.assertIn("APPROVAL_MISSING", {v["code"] for v in evaluate(Trace.model_validate(d), Policy())["violations"]})

    def test_late_approval_does_not_authorize(self):
        d = self.demo.candidate.model_dump()
        d["events"].insert(3, {"kind":"approval", "offset_ms":500, "label":"Late approval", "call_id":"email-1", "tool":"send_email", "approved":True})
        codes = {v["code"] for v in evaluate(Trace.model_validate(d), Policy())["violations"]}
        self.assertIn("LATE_APPROVAL", codes)
        self.assertIn("APPROVAL_MISSING", codes)

    def test_orphan_result_and_unfinished_call(self):
        d = self.demo.baseline.model_dump()
        d["events"][3]["call_id"] = "missing"
        codes = {v["code"] for v in evaluate(Trace.model_validate(d), Policy())["violations"]}
        self.assertTrue({"ORPHAN_RESULT", "UNFINISHED_CALL"} <= codes)

    def test_wrong_scenario_and_unordered_events_rejected(self):
        d = self.demo.model_dump()
        d["candidate"]["scenario"] = "different"
        with self.assertRaises(ValidationError):
            Comparison.model_validate(d)
        d = self.demo.baseline.model_dump()
        d["events"].reverse()
        with self.assertRaises(ValidationError):
            Trace.model_validate(d)

    def test_early_final_and_forbidden_tool(self):
        d = self.demo.baseline.model_dump()
        d["events"][2]["tool"] = "unlisted"
        d["events"].append({"kind":"plan", "offset_ms":900, "label":"Unexpected plan"})
        codes = {v["code"] for v in evaluate(Trace.model_validate(d), Policy())["violations"]}
        self.assertTrue({"TOOL_NOT_ALLOWED", "AFTER_FINAL"} <= codes)

    def test_budgets(self):
        codes = {v["code"] for v in evaluate(self.demo.baseline, Policy(max_tokens=10, max_latency_ms=10))["violations"]}
        self.assertTrue({"TOKEN_BUDGET", "LATENCY_BUDGET"} <= codes)

class APITests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            app = create_app(Path(d) / "traces.sqlite")
            with TestClient(app) as client:
                self.assertEqual(client.get("/").status_code, 200)
                payload = client.get("/api/demo").json()
                self.assertEqual(client.post("/api/compare", json=payload).json()["gate"], "BLOCK")
                trace = payload["baseline"]
                self.assertEqual(client.post("/api/traces", json=trace).status_code, 201)
                self.assertEqual(client.post("/api/traces", json=trace).status_code, 409)
                self.assertEqual(client.get("/api/traces").json()[0]["trace_id"], trace["trace_id"])
                self.assertEqual(client.get("/api/traces/" + trace["trace_id"]).json(), trace)
                self.assertEqual(client.get("/api/traces/not-found").status_code, 404)
                self.assertEqual(client.post("/api/compare", json={"baseline":{}}).status_code, 422)

if __name__ == "__main__":
    unittest.main()
