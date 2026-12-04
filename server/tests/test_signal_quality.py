import unittest
from fastapi.testclient import TestClient
from server.app import app
from server.signal_quality import analyze, demo_report


class SignalQualityTests(unittest.TestCase):
    def test_nominal_stream_is_complete_and_timely(self):
        report = demo_report("nominal", now_ms=1_000_000)
        self.assertEqual(report["status"], "good")
        self.assertEqual(report["coverage_percent"], 100.0)
        self.assertFalse(report["stale"])
        self.assertEqual(report["flags"], [])

    def test_missing_sample_is_detected(self):
        report = demo_report("missing", now_ms=1_000_000)
        self.assertGreater(report["estimated_missing_intervals"], 0)
        self.assertLess(report["coverage_percent"], 100)
        self.assertIn("missing_samples", [f["code"] for f in report["flags"]])

    def test_missing_metric_value_is_reported_and_json_safe(self):
        samples = demo_report("nominal", now_ms=1_000_000)["samples"]
        samples[0]["values"]["hr"] = None
        report = analyze(samples, now_ms=1_000_000)
        self.assertEqual(report["metrics"]["hr"]["missing_values"], 1)
        self.assertIn("missing_values_hr", [f["code"] for f in report["flags"]])
        self.assertIsNone(report["samples"][0]["values"]["hr"])

    def test_stale_stream_is_detected(self):
        report = demo_report("stale", now_ms=1_000_000)
        self.assertTrue(report["stale"])
        self.assertIn("stale", [f["code"] for f in report["flags"]])
        self.assertEqual(report["status"], "poor")

    def test_duplicate_timestamp_and_sequence_are_detected(self):
        report = demo_report("duplicate", now_ms=1_000_000)
        self.assertEqual(report["duplicate_timestamp_count"], 1)
        self.assertEqual(report["duplicate_sequence_count"], 1)
        self.assertIn("duplicates", [f["code"] for f in report["flags"]])

    def test_flatline_is_flagged(self):
        report = demo_report("flatline", now_ms=1_000_000)
        self.assertIn("hr", report["flatline_metrics"])
        self.assertIn("flatline_hr", [f["code"] for f in report["flags"]])

    def test_out_of_range_is_detected(self):
        report = demo_report("out_of_range", now_ms=1_000_000)
        self.assertEqual(report["metrics"]["spo"]["out_of_bounds"], 1)
        self.assertIn("range_spo", [f["code"] for f in report["flags"]])
        self.assertIn("not clinical", report["scope"])

    def test_irregular_timing_and_empty_stream(self):
        report = demo_report("irregular", now_ms=1_000_000)
        self.assertGreater(report["cadence_deviation_count"], 0)
        empty = analyze([], now_ms=1_000_000)
        self.assertEqual(empty["status"], "poor")
        self.assertIn("no_samples", [f["code"] for f in empty["flags"]])

    def test_rejects_unbounded_or_malformed_inputs(self):
        with self.assertRaises(ValueError):
            analyze([{}])
        with self.assertRaises(ValueError):
            analyze([{"timestamp_ms": 1, "sequence": 1, "values": {}}], 10)
        with self.assertRaises(ValueError):
            analyze([{"timestamp_ms": 1, "sequence": 1, "values": {}}] * 121)

    def test_demo_api_and_page(self):
        client = TestClient(app)
        self.assertEqual(client.get("/quality-lab").status_code, 200)
        result = client.get("/api/v1/quality-lab/demo/missing")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["scenario"], "missing")
        self.assertEqual(result.headers["Cache-Control"], "no-store")
        self.assertEqual(client.get("/api/v1/quality-lab/demo/unknown").status_code, 422)
        self.assertIn("signal_quality_lab", client.get("/api/version").json()["features"])


if __name__ == "__main__":
    unittest.main()
