"""人工复核接口；候选建议不作为已批准标签导出。"""

import asyncio
import csv
import io
import json
import os
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field
from src.cs6120.review_store import ReviewStore
from src.event_lab.schemas import Label

router = APIRouter(prefix="/cs6120/review", tags=["cs6120-review"])


def store() -> ReviewStore:
    path = os.getenv("CS6120_REVIEW_DB")
    if not path:
        raise HTTPException(503, "Review database not configured")
    return ReviewStore(Path(path))


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=0)
    label: Label
    state: Literal["approved", "needs_review", "rejected"]
    notes: str = Field(default="", max_length=2000)


@router.get("/pairs")
async def pairs(
    state: Literal["pending", "approved", "needs_review", "rejected", "all"] = "pending",
    offset: int = Query(0, ge=0),
) -> dict:
    from .team_store import TeamStore

    if await asyncio.to_thread(TeamStore(store().path).enabled):
        raise HTTPException(403, "Use assigned blind review; provisional labels are hidden")
    return await asyncio.to_thread(store().listing, state, offset)


@router.post("/pairs/{pair_id}")
async def save(pair_id: str, body: Review, request: Request) -> dict:
    from .team_store import TeamStore

    if await asyncio.to_thread(TeamStore(store().path).enabled):
        raise HTTPException(403, "Use independent review and owner adjudication")
    try:
        return await asyncio.to_thread(
            store().save,
            pair_id,
            body.version,
            body.label.value,
            body.state,
            body.notes,
            request.state.cs6120_user,
        )
    except KeyError as exc:
        raise HTTPException(404, "Unknown pair") from exc
    except ValueError as exc:
        raise HTTPException(409, "Version conflict; reload to preserve another review") from exc


@router.get("/export")
async def export(format: Literal["json", "csv", "jsonl"] = "json") -> Response:
    rows = await asyncio.to_thread(store().approved)
    if format == "csv":
        stream = io.StringIO()
        fields = [
            "pair_id",
            "article_a_id",
            "article_b_id",
            "article_a_language",
            "article_b_language",
            "article_a_title",
            "article_a_text",
            "article_a_published_at",
            "article_b_title",
            "article_b_text",
            "article_b_published_at",
            "ground_truth_label",
            "annotation_source",
            "reviewer",
            "reviewed_at",
            "version",
            "split",
            "notes",
            "source_urls",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            row = {
                **row,
                **{
                    f"article_{side}_{field}": row[f"article_{side}"].get(field)
                    for side in ("a", "b")
                    for field in ("title", "text", "published_at")
                },
            }
            safe = {
                k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
                for k, v in row.items()
            }
            # 防止电子表格将人工备注执行为公式。
            safe = {
                k: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
                for k, v in safe.items()
            }
            writer.writerow(safe)
        body, media = stream.getvalue(), "text/csv"
    elif format == "jsonl":
        allowed = {
            "pair_id",
            "split",
            "event_chain_ids",
            "article_a",
            "article_b",
            "label",
            "as_of",
            "provenance",
            "annotation_source",
        }
        body = "".join(
            json.dumps({k: v for k, v in r.items() if k in allowed}, ensure_ascii=False) + "\n"
            for r in rows
        )
        media = "application/x-ndjson"
    else:
        body, media = (
            json.dumps(
                {"annotation_source": "human_reviewed", "count": len(rows), "pairs": rows},
                ensure_ascii=False,
                indent=2,
            ),
            "application/json",
        )
    return Response(
        body,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="giim-reviewed.{format}"',
            "Cache-Control": "no-store",
        },
    )
