"""Pydantic request/response models — the API contract."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

TaskType = Literal["classification", "extraction", "summarization", "planning", "reasoning"]


class CompletionRequest(BaseModel):
    # Optional now: if omitted, task_type is auto-detected from the prompt
    # content itself (see app/services/task_classifier.py).
    task_type: TaskType | None = None
    prompt: str = Field(min_length=1, max_length=2000)
    # Optional override for testing/demo purposes only — forces a specific
    # model regardless of the routing table. Real callers never set this.
    force_model: Literal["cheap", "strong"] | None = None


class CompletionResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    request_id: str
    task_type: str
    model_used: str
    fallback_used: bool
    routing_reason: str
    response_text: str
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    latency_seconds: float
    finish_reason: str
    created_at: datetime


class StatsResponse(BaseModel):
    total_requests: int
    total_cost_usd: float
    avg_latency_seconds: float
    fallback_rate: float
    requests_by_model: dict[str, int]
    cost_by_model: dict[str, float]


class EvalCaseResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    task_type: str
    prompt: str
    note: str
    expected_model: str
    table_decision: str
    table_correct: bool
    heuristic_decision: str
    heuristic_correct: bool
    embedding_decision: str
    embedding_correct: bool
    embedding_note: str
    trained_decision: str
    trained_correct: bool
    trained_confidence: float
    trained_note: str


class EvalComparisonResponse(BaseModel):
    total_cases: int
    table_accuracy: float
    heuristic_accuracy: float
    embedding_accuracy: float
    trained_accuracy: float
    table_correct_count: int
    heuristic_correct_count: int
    embedding_correct_count: int
    trained_correct_count: int
    cases: list[EvalCaseResult]


class LiveCompareRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    task_type: TaskType | None = None


class TierResult(BaseModel):
    decision: str
    note: str
    confidence: float | None = None


class LiveCompareResponse(BaseModel):
    prompt: str
    resolved_task_type: str
    task_type_note: str
    tier_1a_table: TierResult
    tier_1b_heuristic: TierResult
    tier_2_embedding: TierResult
    tier_3_trained: TierResult
    all_agree: bool


class ErrorDetail(BaseModel):
    type: str
    message: str
    details: dict[str, Any] | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorDetail
