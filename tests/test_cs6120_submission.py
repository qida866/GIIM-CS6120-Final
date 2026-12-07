"""Credential-free tests for the publication boundary and provisional result labeling."""

import json
from pathlib import Path
import tempfile
import unittest

from scripts.cs6120_capture_submission import sanitize
from scripts.cs6120_submission import render


class SubmissionTest(unittest.TestCase):
    def source(self):
        private = "DO_NOT_EXPORT"
        return {
            "paired_completed": 5,
            "recorded_predictions": 10,
            "expected_predictions": 736,
            "not_recorded": 726,
            "completion_status": "PARTIAL_OR_UNKNOWN",
            "differences": {},
            "reviewer": private,
            "modes": {
                name: {
                    "count": 5,
                    "accuracy": 0.8,
                    "macro_f1": 0.7,
                    "completed": 5,
                    "failed": 0,
                    "private": private,
                }
                for name in ("LLM_WITHOUT_RAG", "LLM_WITH_RAG")
            },
            "provenance": {
                "created_at": "2026-12-07",
                "private_path": private,
                "configuration": {
                    "model": {"name": "qwen3:4b", "digest": "digest", "private": private},
                    "credential": private,
                },
            },
            "paired_cases": [
                {
                    "pair_id": str(i),
                    "category": "both_correct",
                    "label": "SAME_EVENT",
                    "reviewer": private,
                    "without_rag": {
                        "status": "SUCCESS",
                        "prediction": "SAME_EVENT",
                        "explanation": private,
                    },
                    "with_rag": {
                        "status": "SUCCESS",
                        "prediction": "SAME_EVENT",
                        "retrieved_evidence": [{"text": private}],
                    },
                }
                for i in range(5)
            ],
        }

    def test_publication_excludes_private_fields_and_bounds_case_examples(self):
        data = sanitize(self.source(), "https://example.org")
        self.assertNotIn("DO_NOT_EXPORT", json.dumps(data))
        self.assertEqual(data["paired_outcomes"], {"both_correct": 5})
        self.assertEqual(len(data["paired_cases"]), 3)
        self.assertEqual(data["modes"]["LLM_WITH_RAG"]["count"], 5)

    def test_partial_report_preserves_actual_denominator_and_no_final_claim(self):
        data = sanitize(self.source(), "https://example.org")
        with tempfile.TemporaryDirectory() as directory:
            render(data, Path(directory))
            report = (Path(directory) / "FINAL_PROJECT_REPORT.md").read_text()
            self.assertIn("PARTIAL - PROVISIONAL REPORT", report)
            self.assertIn("5/368", report)
            self.assertIn("both_correct: 5", report)
            self.assertNotIn("DO_NOT_EXPORT", report)

    def test_credential_or_path_bearing_origin_rejected(self):
        for origin in (
            "http://example.org",
            "https://user:password@example.org",
            "https://example.org/cs6120",
            "https://example.org?key=value",
        ):
            with self.assertRaises(ValueError):
                sanitize(self.source(), origin)

    def test_complete_report_and_speech_do_not_claim_pending_evaluation(self):
        data = sanitize(self.source(), "https://example.org")
        data.update(paired_completed=368, recorded_predictions=736, not_recorded=0,
                    completion_status="COMPLETE")
        for mode in data["modes"].values():
            mode.update(count=368, completed=358, failed=10)
        with tempfile.TemporaryDirectory() as directory:
            render(data, Path(directory))
            report = (Path(directory) / "FINAL_PROJECT_REPORT.md").read_text()
            speech = (Path(directory) / "ONE_MINUTE_SCRIPT.md").read_text()
            self.assertIn("**COMPLETE**", report)
            self.assertIn("358 / 10", report)
            self.assertNotIn("Remaining work resumes", report)
            self.assertNotIn("still partial", speech)
            self.assertIn("80.00%", speech)
            self.assertTrue(110 <= len(speech.split("\n\n")[1].split()) <= 130)


if __name__ == "__main__":
    unittest.main()
