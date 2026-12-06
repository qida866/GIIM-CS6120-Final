"""下载已记录的指标；不用浏览器 Blob，兼容受保护的同源代理。"""

import csv
import io
import json
from typing import Literal

from fastapi.responses import Response


def measured_export(data: dict, format: Literal["json", "csv"]) -> Response:
    if format == "json":
        body, media = json.dumps(data, ensure_ascii=False, indent=2), "application/json"
    else:
        stream = io.StringIO()
        fields = [
            "mode",
            "count",
            "completed",
            "failed",
            "accuracy",
            "macro_f1",
            "macro_precision",
            "macro_recall",
            "invalid_response_rate",
            "mean_inference_ms",
            "median_inference_ms",
            "mean_retrieval_ms",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for mode, value in data.get("modes", {}).items():
            if mode not in {"EMBEDDING_BASELINE", "LLM_WITHOUT_RAG", "LLM_WITH_RAG"}:
                raise ValueError("Unexpected evaluation mode")
            writer.writerow(
                {
                    **value,
                    "mode": mode,
                    "mean_inference_ms": value["inference_ms"]["mean"],
                    "median_inference_ms": value["inference_ms"]["median"],
                    "mean_retrieval_ms": value["retrieval_ms"]["mean"],
                }
            )
        body, media = stream.getvalue(), "text/csv"
    return Response(
        body,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="giim-evaluation.{format}"',
            "Cache-Control": "no-store",
        },
    )
