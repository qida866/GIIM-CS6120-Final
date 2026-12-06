"""从实际预测生成指标、混淆矩阵和逐项错误记录。"""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from src.event_lab.metrics import summarize


def report(output: Path, rows: list[dict]) -> None:
    # 续跑不覆盖旧摘要；预测记录只追加。
    destination = (
        output
        if not (output / "metrics.json").exists()
        else output / ("summary-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f"))
    )
    destination.mkdir(exist_ok=True)
    modes = sorted({r["mode"] for r in rows})
    metrics = {mode: summarize([r for r in rows if r["mode"] == mode]) for mode in modes}
    metrics["per_language_pair"] = {
        mode: {
            lang: summarize([r for r in rows if r["mode"] == mode and r["language_pair"] == lang])
            for lang in sorted({r["language_pair"] for r in rows})
        }
        for mode in modes
    }
    (destination / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    with (destination / "confusion_matrix.csv").open("x") as stream:
        writer = csv.writer(stream)
        writer.writerow(["mode", "actual", "predicted", "count"])
        for mode in modes:
            for actual, predictions in metrics[mode]["confusion_matrix"].items():
                for predicted, count in predictions.items():
                    writer.writerow([mode, actual, predicted, count])
    config_path = output / "evaluation_config.json"
    sources = (
        json.loads(config_path.read_text()).get("configuration", {}).get("annotation_sources", [])
        if config_path.exists()
        else []
    )
    provenance = (
        "Human-reviewed frozen dataset; inspect split, sample counts and limitations."
        if sources == ["human_reviewed"]
        else "Preliminary engineering data; not a formal human-validated research benchmark."
    )
    lines = [
        "# Actual error analysis",
        "",
        provenance,
    ]
    for row in rows:
        predicted = row["result"].get("prediction")
        if predicted != row["label"]:
            lines.append(
                f"- {row['pair_id']} / {row['mode']}: expected {row['label']}, obtained {predicted}; error {row['result'].get('error')}"
            )
    pairs = {r["pair_id"] for r in rows}
    changed = improved = worsened = both_correct = both_wrong = 0
    for pair in pairs:
        values = {r["mode"]: r for r in rows if r["pair_id"] == pair}
        if {"LLM_WITHOUT_RAG", "LLM_WITH_RAG"} <= values.keys():
            a, b = values["LLM_WITHOUT_RAG"], values["LLM_WITH_RAG"]
            label = a["label"]
            pa, pb = a["result"].get("prediction"), b["result"].get("prediction")
            pa = pa if a["result"].get("status") == "SUCCESS" else None
            pb = pb if b["result"].get("status") == "SUCCESS" else None
            both_correct += pa == label and pb == label
            both_wrong += pa != label and pb != label
            changed += pa != pb
            improved += pa != label and pb == label
            worsened += pa == label and pb != label
    (destination / "paired_comparison.json").write_text(
        json.dumps(
            {
                "both_correct": both_correct,
                "both_incorrect": both_wrong,
                "rag_corrects": improved,
                "rag_regresses": worsened,
                "prediction_changes": changed,
                "note": "Pairs with both modes recorded only; failures count as incorrect. Descriptive counts, not a significance claim.",
            },
            indent=2,
        )
    )
    lines += [
        "",
        f"Paired changes: {changed}; improvements: {improved}; regressions: {worsened}. Failures remain in denominators.",
    ]
    (destination / "error_analysis.md").write_text("\n".join(lines) + "\n")
    summary = [
        "# Event Lab measured evaluation",
        "",
        provenance,
        "",
        "| Mode | N | Accuracy | Macro-F1 | Invalid rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for mode in modes:
        m = metrics[mode]
        summary.append(
            f"| {mode} | {m['count']} | {m['accuracy']} | {m['macro_f1']} | {m['invalid_response_rate']} |"
        )
    (destination / "evaluation_summary.md").write_text("\n".join(summary) + "\n")
