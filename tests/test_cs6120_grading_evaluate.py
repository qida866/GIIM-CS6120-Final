"""Frozen ground truth stays local; interrupted paired results never become success."""

import json
import sys
import hashlib
from pathlib import Path
import pytest
from scripts.cs6120_grading_evaluate import dataset, public_pair, append_pair, main
from src.cs6120.evaluation import evaluation
from src.event_lab.dataset import load_dataset
from src.event_lab.retrieval import near_duplicate
from src.event_lab.encoding import LabError


def frozen(tmp_path):
    row = json.loads(Path("evaluation/event_lab/pairs.jsonl").read_text().splitlines()[0])
    row.update(annotation_source="human_reviewed", split="test")
    raw = json.dumps(row) + "\n"
    (tmp_path / "reviewed.jsonl").write_text(raw)
    (tmp_path / "manifest.json").write_text(
        json.dumps({"status": "READY", "dataset_sha256": hashlib.sha256(raw.encode()).hexdigest()})
    )
    return row


def test_dry_run_never_calls_network_or_creates_output(tmp_path, monkeypatch, capsys):
    import urllib.request

    frozen(tmp_path)
    monkeypatch.setattr(
        urllib.request, "build_opener", lambda *a: pytest.fail("network in dry run")
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate",
            "--frozen",
            str(tmp_path),
            "--output",
            str(tmp_path / "output"),
            "--url",
            "https://example.test",
            "--stop-at",
            "2026-12-07T15:15:00-08:00",
        ],
    )
    main()
    assert json.loads(capsys.readouterr().out)["predictions"] == 2
    assert not (tmp_path / "output").exists()


def test_no_label_leakage_and_tampered_freeze_rejected(tmp_path):
    row = frozen(tmp_path)
    rows, _ = dataset(tmp_path)
    payload = public_pair(rows[0])
    assert set(payload) == {
        "article_a",
        "article_b",
        "as_of",
        "model",
        "top_k",
        "context_budget",
        "include_undated",
    }
    assert payload["article_a"] == row["article_a"]
    (tmp_path / "reviewed.jsonl").write_text("{}")
    with pytest.raises(ValueError, match="changed"):
        dataset(tmp_path)


def test_both_modes_failures_retained_and_empty_run_is_partial(tmp_path):
    row = frozen(tmp_path)
    (tmp_path / "evaluation_config.json").write_text(
        json.dumps({"configuration": {"expected_predictions": 2}})
    )
    assert evaluation(tmp_path)["not_recorded"] == 2
    result = {"status": "ERROR", "prediction": None, "timing": {}}
    append_pair(tmp_path / "predictions.jsonl", row, {"without_rag": result, "with_rag": result})
    report = evaluation(tmp_path)
    assert report["recorded_predictions"] == 2
    assert all(m["accuracy"] == 0 and m["failed"] == 1 for m in report["modes"].values())


@pytest.mark.parametrize(
    "a,b",
    [
        ("abc", "ABC"),
        ("short one", "short two"),
        ("x" * 40, "x" * 38 + "yy"),
        ("x" * 40, "x" * 35 + "yyyyy"),
        ("x" * 40, "prefix " + "x" * 40 + " suffix"),
        ("中文新闻事件" * 10, "中文新闻事件" * 9 + "不同后续内容"),
        ("abc " * 30, "abc " * 29 + "xyz "),
        ("xyz " * 30, "abc " * 30),
    ],
)
def test_dataset_upper_bound_preserves_exact_leakage_decision(tmp_path, a, b):
    template = json.loads(Path("evaluation/event_lab/pairs.jsonl").read_text().splitlines()[0])
    rows = []
    for i, text in enumerate([a, b]):
        r = json.loads(json.dumps(template))
        r.update(pair_id=str(i), split=["validation", "test"][i], event_chain_ids=[str(i)])
        r["article_a"]["text"] = text
        r["article_b"]["text"] = str(i)
        rows.append(r)
    path = tmp_path / "pairs.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    if near_duplicate(a, b):
        with pytest.raises(LabError, match="article_split_leakage"):
            load_dataset(path)
    else:
        assert len(load_dataset(path)[0]) == 2


def test_http_runner_checkpoints_and_refuses_configuration_drift(tmp_path, monkeypatch, capsys):
    import io
    import urllib.request
    from types import SimpleNamespace
    import scripts.cs6120_grading_evaluate as runner

    frozen(tmp_path)
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    manifest["corpus_sha256"] = "corpus-hash"
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    state = {"submissions": 0, "code_sha256": "implementation-hash"}
    model = {"name": "qwen3:4b", "digest": "model-hash"}
    config = {
        "temperature": 0,
        "context": 16384,
        "max_output_tokens": 1024,
        "keep_alive_seconds": 300,
        "prefill_batch_size": 64,
    }

    def open_request(request, timeout):
        route = request.full_url.split("/cs6120/")[1]
        if route == "status":
            data = {
                "ollama": {"active_model": model, "configuration": config},
                "evaluation_protocol": {
                    "code_sha256": state["code_sha256"],
                    "corpus_sha256": "corpus-hash",
                },
            }
        elif route == "corpus":
            data = {"verified_at": "frozen-scan-time"}
        elif route == "analyses":
            state["submissions"] += 1
            body = json.loads(request.data)
            assert "label" not in body["pair"] and "annotation_source" not in body["pair"]
            data = {"job_id": "job-1"}
        else:
            assert route == "analyses/job-1"
            failed = {"status": "ERROR", "prediction": None, "timing": {}}
            data = {"status": "COMPLETED", "result": {"without_rag": failed, "with_rag": failed}}
        return io.BytesIO(json.dumps(data).encode())

    monkeypatch.setattr(
        urllib.request, "build_opener", lambda *a: SimpleNamespace(open=open_request)
    )
    monkeypatch.setattr(runner.time, "sleep", lambda *_: None)
    output = tmp_path / "output"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate",
            "--frozen",
            str(tmp_path),
            "--output",
            str(output),
            "--url",
            "https://example.test",
            "--stop-at",
            "2099-01-01T00:00:00+00:00",
            "--execute-approved-evaluation",
        ],
    )
    main()
    saved = (output / "predictions.jsonl").read_bytes()
    assert state["submissions"] == 1 and not (output / "inflight.json").exists()
    main()
    assert state["submissions"] == 1 and (output / "predictions.jsonl").read_bytes() == saved
    state["code_sha256"] = "changed-server"
    with pytest.raises(ValueError, match="changed"):
        main()
    assert (output / "predictions.jsonl").read_bytes() == saved
    assert not (output / ".running").exists()


def test_inflight_resume_never_resubmits(tmp_path, monkeypatch):
    import urllib.request

    frozen(tmp_path)
    output = tmp_path / "output"
    output.mkdir()
    (output / "inflight.json").write_text('{"job_id":"preserve"}')
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a: None)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate",
            "--frozen",
            str(tmp_path),
            "--output",
            str(output),
            "--url",
            "https://example.test",
            "--stop-at",
            "2099-01-01T00:00:00+00:00",
            "--execute-approved-evaluation",
        ],
    )
    with pytest.raises(ValueError, match="Previous job"):
        main()
    assert (output / "inflight.json").exists() and not (output / ".running").exists()


def test_dry_run_rejects_page_url_instead_of_origin(tmp_path, monkeypatch):
    frozen(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate",
            "--frozen",
            str(tmp_path),
            "--output",
            str(tmp_path / "output"),
            "--url",
            "https://example.test/cs6120",
            "--stop-at",
            "2099-01-01T00:00:00+00:00",
        ],
    )
    with pytest.raises(SystemExit) as failure:
        main()
    assert failure.value.code == 2
    assert not (tmp_path / "output").exists()


def test_public_split_summary_contains_no_labels_or_reviewer_data(tmp_path):
    from src.cs6120.progress import frozen_split_status

    frozen(tmp_path)
    p = tmp_path / "manifest.json"
    m = json.loads(p.read_text())
    m["created_at"] = "2026-12-07"
    p.write_text(json.dumps(m))
    result = frozen_split_status(tmp_path)
    assert result["test_pairs"] == 1 and result["validation_pairs"] == 0
    assert set(result) == {
        "status",
        "test_pairs",
        "validation_pairs",
        "dataset_sha256",
        "frozen_at",
    }
