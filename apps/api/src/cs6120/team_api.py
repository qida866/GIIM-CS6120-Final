"""分配给当前用户的盲审接口及所有者专用裁决。"""

import asyncio
from typing import Literal
from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from .review_api import store
from .team_store import TeamStore
from .team_adjudication import adjudicate, agreement

router = APIRouter(prefix="/cs6120/review/team", tags=["cs6120-team"])


class Vote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=0)
    label: Literal["SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT", "UNRELATED_EVENTS", "UNSURE"]
    notes: str = Field(default="", max_length=2000)
    state: Literal["draft", "submitted"]


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=0)
    signature: str = Field(pattern=r"^[0-9a-f]{64}$")
    label: Literal["SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT", "UNRELATED_EVENTS"]
    notes: str = Field(min_length=1, max_length=2000)
    reject: bool = False


def owner(request: Request) -> None:
    if request.state.cs6120_role != "owner":
        raise HTTPException(403, "Owner adjudicator required")


@router.get("")
async def assigned(request: Request, offset: int = Query(0, ge=0), pending: bool = True) -> dict:
    data = await asyncio.to_thread(
        TeamStore(store().path).assigned, request.state.cs6120_user, offset, pending
    )
    return {**data, "username": request.state.cs6120_user, "role": request.state.cs6120_role}


@router.post("/vote/{pair_id}")
async def vote(pair_id: str, body: Vote, request: Request) -> dict:
    try:
        return await asyncio.to_thread(
            TeamStore(store().path).vote,
            pair_id,
            request.state.cs6120_user,
            body.version,
            body.label.replace("UNRELATED_EVENTS", "UNRELATED_EVENT"),
            body.notes,
            body.state,
        )
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/adjudication")
async def queue(request: Request, offset: int = Query(0, ge=0)) -> dict:
    owner(request)
    return {"rows": await asyncio.to_thread(TeamStore(store().path).adjudication_queue, offset)}


@router.post("/adjudication/{pair_id}")
async def decide(pair_id: str, body: Decision, request: Request) -> dict:
    owner(request)
    try:
        return await asyncio.to_thread(
            adjudicate,
            TeamStore(store().path),
            pair_id,
            request.state.cs6120_user,
            body.version,
            body.signature,
            body.label.replace("UNRELATED_EVENTS", "UNRELATED_EVENT"),
            body.notes,
            body.reject,
        )
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/agreement")
async def stats(request: Request) -> dict:
    owner(request)
    return await asyncio.to_thread(agreement, TeamStore(store().path))
