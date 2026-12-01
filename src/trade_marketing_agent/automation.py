"""Safe local orchestration entry point.

It never creates ads or changes external systems. Live reads are opt-in through
the existing GA4 CLI and Meta reader credentials; absent credentials remain
explicitly unavailable.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .dashboard import build_dashboard


def run(*, dashboard_output="reports/dashboard.html"):
    result = {"status": "ready", "external_writes": False, "ga4": "not_configured", "meta": "not_configured"}
    if os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("GOOGLE_OAUTH_TOKEN_FILE"):
        result["ga4"] = "configured_for_explicit_live_read"
    if os.getenv("META_ACCESS_TOKEN") and os.getenv("META_AD_ACCOUNT_ID"):
        result["meta"] = "configured_for_explicit_live_read"
    result["dashboard"] = str(build_dashboard(output=dashboard_output))
    Path("reports").mkdir(exist_ok=True)
    Path("reports/automation-status.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result

if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
