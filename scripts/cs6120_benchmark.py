"""冻结实际检索提示，再比较本地模型配置；候选不作为准确率真值。"""

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import time

import httpx

from src.event_lab.schemas import Prediction
from src.event_lab.service import validate_citations
from scripts.cs6120_benchmark_fixture import prepare
from src.llm.ollama import OllamaClient
from src.llm.schema import LLMRequest


def validate(raw: str, context: list[dict]) -> dict:
    prediction = Prediction.model_validate_json(raw)
    # 校验只需实际证据标识和引文；其他字段不参与该校验。
    from types import SimpleNamespace

    ledger = SimpleNamespace(evidence=[SimpleNamespace(**r) for r in context])
    validate_citations(prediction, ledger)
    return prediction.model_dump(mode="json")


async def benchmark(args: argparse.Namespace) -> None:
    raw = args.fixture.read_bytes()
    fixture = json.loads(raw)
    args.output.mkdir(parents=True, exist_ok=False)
    provider = OllamaClient()
    trace = {}

    async def response_hook(response: httpx.Response) -> None:
        if response.request.url.path == "/api/chat":
            await response.aread()
            data = response.json()
            trace.clear()
            trace.update(
                {
                    k: data.get(k)
                    for k in (
                        "total_duration",
                        "load_duration",
                        "prompt_eval_duration",
                        "eval_duration",
                        "prompt_eval_count",
                        "eval_count",
                        "done_reason",
                    )
                }
            )

    provider.client.event_hooks["response"] = [response_hook]
    metadata = await provider.metadata()
    config = {
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "model": metadata,
        "contexts": args.contexts,
        "batches": args.batches,
        "repeat": args.repeat,
        "num_gpu": provider.num_gpu,
        "temperature": provider.temperature,
        "max_tokens": provider.max_tokens,
        "seed": 42,
        "keep_alive": args.keep_alive,
        "quality": "No human gold labels; report validity and label stability only.",
    }
    (args.output / "config.json").write_text(json.dumps(config, indent=2))
    try:
        for context in args.contexts:
            for batch in args.batches:
                provider.context, provider.batch_size, provider.keep_alive = (
                    context,
                    batch,
                    args.keep_alive,
                )
                for row in fixture["rows"][: args.rows]:
                    # 每个模式独立冷启动，再重复相同请求测量热启动，不让第二模式获益。
                    await provider._request(
                        "POST", "/api/generate", json={"model": provider.model, "keep_alive": 0}
                    )
                    for repeat in range(args.repeat):
                        started = time.perf_counter()
                        trace.clear()
                        record = {
                            "example": row["example"],
                            "mode": row["mode"],
                            "context": context,
                            "batch": batch,
                            "repeat": repeat,
                            "warmth": "cold" if repeat == 0 or not args.keep_alive else "warm",
                        }
                        try:
                            req = LLMRequest.model_validate(
                                {
                                    **row["request"],
                                    "model": provider.model,
                                    "temperature": provider.temperature,
                                    "max_tokens": provider.max_tokens,
                                }
                            )
                            result = await provider.chat(req)
                            record.update(
                                status="SUCCESS",
                                prediction=validate(result.content, row["context"]),
                                usage=result.usage.model_dump(),
                                digest=result.model_digest,
                            )
                        except Exception as exc:
                            record.update(status="ERROR", error=str(exc))
                        record.update(
                            wall_seconds=time.perf_counter() - started, ollama=trace.copy()
                        )
                        with (args.output / "measurements.jsonl").open("a") as stream:
                            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                            stream.flush()
                            os.fsync(stream.fileno())
                        print(
                            json.dumps(
                                {
                                    k: v
                                    for k, v in record.items()
                                    if k not in {"prediction", "ollama"}
                                }
                            ),
                            flush=True,
                        )
                        if (
                            record.get("error", "").startswith("local_provider_")
                            or record.get("error") == "local_model_unavailable_or_timeout"
                        ):
                            raise RuntimeError(
                                "Provider instability: stop benchmark and inspect logs"
                            )
    finally:
        await provider._request(
            "POST", "/api/generate", json={"model": provider.model, "keep_alive": 0}
        )
        await provider.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "run"])
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--contexts", nargs="+", type=int, choices=[4096, 8192, 16384], default=[8192]
    )
    parser.add_argument("--batches", nargs="+", type=int, choices=[64, 256], default=[64])
    parser.add_argument("--repeat", type=int, choices=[1, 2, 3], default=2)
    parser.add_argument("--rows", type=int, choices=[2, 6], default=6)
    parser.add_argument("--keep-alive", type=int, choices=[0, 300], default=0)
    args = parser.parse_args()
    asyncio.run(
        prepare(args.fixture, args.output) if args.command == "prepare" else benchmark(args)
    )
