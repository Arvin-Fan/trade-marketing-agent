"""Local draft only: hypotheses must be supplied by the operator."""
from dataclasses import dataclass


@dataclass(frozen=True)
class TestPlan:
    hypothesis: str
    countries: tuple[str, ...]
    audiences: tuple[str, ...]
    creative_ids: tuple[str, ...]
    landing_page: str
    objective: str
    proposed_daily_budget: float | None = None
    currency: str | None = None
    status: str = "draft_only"
    # No API execution or budget mutation methods are provided.

def optimization_readiness(records_count: int):
    return {"status": "awaiting_review", "reason": "No decision engine implemented; requires verified data and human review", "records_count": records_count}
