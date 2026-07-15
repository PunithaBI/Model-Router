"""POST /complete, GET /requests/{id}, GET /stats — the API surface for the router."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.errors import AppError, RequestNotFoundError
from app.models import RequestLog
from app.schemas import CompletionRequest, CompletionResponse, StatsResponse
from app.services.router import route_and_complete

router = APIRouter(tags=["completions"])


@router.post("/complete", response_model=CompletionResponse)
async def complete(req: CompletionRequest, db: AsyncSession = Depends(get_db)):
    log = RequestLog(task_type=req.task_type or "pending", prompt=req.prompt, model_used="pending", routing_reason="")

    try:
        result = await route_and_complete(req.task_type, req.prompt, req.force_model)
        log.task_type = result["task_type"]  # may differ from req.task_type if it was auto-detected
        log.model_used = result["model_used"]
        log.fallback_used = result["fallback_used"]
        log.routing_reason = result["routing_reason"]
        log.response_text = result["response_text"]
        log.prompt_tokens = result["prompt_tokens"]
        log.completion_tokens = result["completion_tokens"]
        log.cost_usd = result["cost_usd"]
        log.latency_seconds = result["latency_seconds"]
        log.finish_reason = result["finish_reason"]
        log.status = "completed"
    except AppError as exc:
        log.model_used = exc.details.get("model") or exc.details.get("primary") or "unknown"
        log.status = "failed"
        log.error = {"type": exc.error_type, "message": exc.message, "details": exc.details}
        db.add(log)
        await db.commit()
        raise  # let the registered error handler build the response envelope

    db.add(log)
    await db.commit()
    await db.refresh(log)

    return CompletionResponse(
        request_id=log.id,
        task_type=log.task_type,
        model_used=log.model_used,
        fallback_used=log.fallback_used,
        routing_reason=log.routing_reason,
        response_text=log.response_text,
        prompt_tokens=log.prompt_tokens,
        completion_tokens=log.completion_tokens,
        cost_usd=log.cost_usd,
        latency_seconds=log.latency_seconds,
        finish_reason=log.finish_reason,
        created_at=log.created_at,
    )


@router.get("/requests/{request_id}", response_model=CompletionResponse)
async def get_request(request_id: str, db: AsyncSession = Depends(get_db)):
    log = await db.get(RequestLog, request_id)
    if log is None or log.status != "completed":
        raise RequestNotFoundError(f"No completed request found with id {request_id}", details={"request_id": request_id})

    return CompletionResponse(
        request_id=log.id,
        task_type=log.task_type,
        model_used=log.model_used,
        fallback_used=log.fallback_used,
        routing_reason=log.routing_reason,
        response_text=log.response_text,
        prompt_tokens=log.prompt_tokens,
        completion_tokens=log.completion_tokens,
        cost_usd=log.cost_usd,
        latency_seconds=log.latency_seconds,
        finish_reason=log.finish_reason,
        created_at=log.created_at,
    )


@router.get("/stats", response_model=StatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RequestLog).where(RequestLog.status == "completed"))
    logs = result.scalars().all()

    if not logs:
        return StatsResponse(
            total_requests=0, total_cost_usd=0.0, avg_latency_seconds=0.0,
            fallback_rate=0.0, requests_by_model={}, cost_by_model={},
        )

    requests_by_model: dict[str, int] = {}
    cost_by_model: dict[str, float] = {}
    for log in logs:
        requests_by_model[log.model_used] = requests_by_model.get(log.model_used, 0) + 1
        cost_by_model[log.model_used] = round(cost_by_model.get(log.model_used, 0.0) + log.cost_usd, 8)

    return StatsResponse(
        total_requests=len(logs),
        total_cost_usd=round(sum(log_row.cost_usd for log_row in logs), 8),
        avg_latency_seconds=round(sum(log_row.latency_seconds for log_row in logs) / len(logs), 3),
        fallback_rate=round(sum(1 for log_row in logs if log_row.fallback_used) / len(logs), 3),
        requests_by_model=requests_by_model,
        cost_by_model=cost_by_model,
    )
