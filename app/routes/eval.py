"""GET /eval/compare -- runs both routing strategies against the hand-labeled
eval set. POST /eval/compare-live -- runs all four tiers against ANY prompt
you provide, not just the fixed eval set."""
from fastapi import APIRouter

from app.schemas import EvalComparisonResponse, LiveCompareRequest, LiveCompareResponse
from app.services.comparison import run_comparison
from app.services.live_compare import compare_all_tiers_live

router = APIRouter(tags=["eval"])


@router.get("/eval/compare", response_model=EvalComparisonResponse)
async def compare_routing_methods():
    return run_comparison()


@router.post("/eval/compare-live", response_model=LiveCompareResponse)
async def compare_routing_methods_live(req: LiveCompareRequest):
    return compare_all_tiers_live(req.prompt, req.task_type)
