"""
Model Router Service — Stage 2 practice project.

Run locally:
    uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import Base, engine
from app.errors import register_error_handlers
from app.routes import completions, eval, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Model Router Service",
    description="Stage 2 practice project: model routing, token economics, latency tracking, documented failure modes.",
    version="1.0.0",
    lifespan=lifespan,
)

register_error_handlers(app)
app.include_router(health.router)
app.include_router(completions.router)
app.include_router(eval.router)
