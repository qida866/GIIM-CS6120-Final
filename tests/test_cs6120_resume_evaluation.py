"""Network-free recovery/transport regressions; never load models or real accounts."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts.cs6120_resume_evaluation import (
    APIError, Client, result_from_job, validate_saved, validate_protocol, submit_available,
)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.credential = self.root / "credentials"
        self.credential.write_text("Username: synthetic\nPassword: test-placeholder\n")
        self.log = self.root / "attempts.jsonl"

    def client(self):
        return Client("http://127.0.0.1:18005", "https://demo.example", self.credential, self.log)

    def test_reject_non_loopback_before_reading_credentials(self):
        for endpoint in ["http://example.com", "http://127.0.0.1@evil.example", "https://127.0.0.1"]:
            with self.assertRaises(ValueError):
                Client(endpoint, "https://demo.example", Path("missing"), self.log)

    @patch("scripts.cs6120_resume_evaluation.time.sleep")
    @patch("scripts.cs6120_resume_evaluation.http.client.HTTPConnection")
    def test_read_timeout_reconnects_without_leaking_credentials(self, factory, sleep):
        broken, healthy = Mock(), Mock()
        broken.request.side_effect = TimeoutError()
        response = Mock(status=200)
        response.read.return_value = b'{"status":"COMPLETED"}'
        healthy.getresponse.return_value = response
        factory.side_effect = [broken, healthy]
        self.assertEqual(self.client()("analyses/id")["status"], "COMPLETED")
        broken.close.assert_called_once()
        self.assertNotIn("test-placeholder", self.log.read_text())
        self.assertNotIn("Authorization", self.log.read_text())

    @patch("scripts.cs6120_resume_evaluation.time.sleep")
    @patch("scripts.cs6120_resume_evaluation.http.client.HTTPConnection")
    def test_read_retry_exhaustion_is_bounded(self, factory, sleep):
        factory.return_value.request.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.client()("analyses/id")
        self.assertEqual(factory.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch("scripts.cs6120_resume_evaluation.http.client.HTTPConnection")
    def test_ambiguous_post_is_never_retried(self, factory):
        factory.return_value.getresponse.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.client()("analyses", {"operation": "compare"})
        self.assertEqual(factory.call_count, 1)

    @patch("scripts.cs6120_resume_evaluation.http.client.HTTPConnection")
    def test_expired_job_is_distinguishable(self, factory):
        response = Mock(status=404)
        response.read.return_value = b'{}'
        factory.return_value.getresponse.return_value = response
        with self.assertRaises(APIError) as raised:
            self.client()("analyses/expired")
        self.assertEqual(raised.exception.status, 404)
        self.assertEqual(factory.call_count, 1)

    def test_reject_duplicate_partial_unknown_and_relabeled_records(self):
        rows = [{"pair_id": "p", "label": "SAME_EVENT"}]
        a = {"pair_id": "p", "mode": "LLM_WITHOUT_RAG", "label": "SAME_EVENT"}
        b = {**a, "mode": "LLM_WITH_RAG"}
        self.assertEqual(len(validate_saved(rows, [a, b])), 2)
        for bad in [[a], [a, b, a], [a, {**b, "pair_id": "other"}],
                    [a, {**b, "label": "UNRELATED_EVENTS"}]]:
            with self.assertRaises(ValueError):
                validate_saved(rows, bad)

    def test_rejected_citations_stay_failed(self):
        failed = {"status": "ERROR", "error": "unsupported_citation_quote", "prediction": None}
        result = {"without_rag": failed, "with_rag": failed}
        self.assertEqual(result_from_job({"status": "COMPLETED", "result": result},
                                        {"model": {"digest": "frozen"}}), result)

    def test_reject_wrong_model_and_unfinished_job(self):
        for record in [{"status": "RUNNING"}, {"status": "COMPLETED", "result": {
                "without_rag": {"status": "SUCCESS", "model_digest": "changed"}}}]:
            with self.assertRaises(ValueError):
                result_from_job(record, {"model": {"digest": "frozen"}})

    def test_changed_inference_code_fails_closed(self):
        status = {"ollama": {"configuration": {}, "active_model": "model"},
                  "evaluation_protocol": {"code_sha256": "changed"}}
        with self.assertRaises(ValueError):
            validate_protocol(status, {"model": "model", "code_sha256": "frozen"}, {})

    @patch("scripts.cs6120_resume_evaluation.time.sleep")
    @patch("scripts.cs6120_resume_evaluation.time.time", return_value=100)
    def test_definite_busy_retries_but_ambiguous_submission_preserves_marker(self, clock, sleep):
        row = {"pair_id": "p", "article_a": {}, "article_b": {}, "as_of": "date"}
        marker = self.root / "inflight.json"
        client = Mock(side_effect=[APIError(429), {"job_id": "id"}])
        self.assertEqual(submit_available(client, row, marker, self.log, 1000), {"job_id": "id"})
        self.assertEqual(client.call_count, 2)
        marker.unlink()
        client = Mock(side_effect=TimeoutError())
        with self.assertRaises(TimeoutError):
            submit_available(client, row, marker, self.log, 1000)
        self.assertTrue(marker.exists())
        self.assertEqual(client.call_count, 1)

    @patch("scripts.cs6120_resume_evaluation.time.time", return_value=100)
    def test_stop_deadline_prevents_admission(self, clock):
        client = Mock()
        self.assertIsNone(submit_available(client, {}, self.root / "inflight.json", self.log, 400))
        client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
