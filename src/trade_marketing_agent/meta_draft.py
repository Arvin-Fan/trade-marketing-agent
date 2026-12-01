"""Local-only ad draft. It never calls Meta APIs."""
from datetime import UTC, datetime


def create_draft(name: str = "B2B marketing pilot", objective: str = "LEAD_GENERATION"):
    return {"status":"draft","publishable":False,"source":"local_only","created_at":datetime.now(UTC).isoformat(),"name":name,"objective":objective,"platform":"facebook","requires_review":["audience","creative","budget","landing_page","tracking"]}
