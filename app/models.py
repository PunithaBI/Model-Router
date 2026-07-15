"""SQLAlchemy ORM models. RequestLog is the permanent record of every routing
decision, cost, and latency — this IS the 'cost and latency report' the
Stage 2 acceptance gate requires ('captured for every run')."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class RequestLog(Base):
    __tablename__ = "request_logs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    task_type: Mapped[str] = mapped_column(String(50))
    prompt: Mapped[str] = mapped_column(String(2000))

    # routing decision
    model_used: Mapped[str] = mapped_column(String(50))
    fallback_used: Mapped[bool] = mapped_column(default=False)
    routing_reason: Mapped[str] = mapped_column(String(200))

    # token economics
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)

    # latency
    latency_seconds: Mapped[float] = mapped_column(Float, default=0.0)

    # outcome / failure modes
    status: Mapped[str] = mapped_column(String(20), default="completed")  # completed | failed
    finish_reason: Mapped[str] = mapped_column(String(20), default="stop")  # stop | length
    error: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    response_text: Mapped[str | None] = mapped_column(String(2000), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
