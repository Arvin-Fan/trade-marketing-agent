"""Shared daily, weekly and monthly report structure; no invented findings."""
from datetime import date

from .models import DataGap, MetricRecord

PERIODS = {"daily", "weekly", "monthly"}

def build_report(period: str, start: date, end: date,
                 records: list[MetricRecord], gaps: list[DataGap]):
    if period not in PERIODS or end < start:
        raise ValueError("Invalid report period or date window")
    if any(not start <= row.day <= end for row in records):
        raise ValueError("Record outside report window")
    return {
        "period": period, "start": start.isoformat(), "end": end.isoformat(),
        "status": "data_unavailable" if not records else "unreviewed",
        "records": [row.to_dict() for row in records],
        "data_gaps": [{"source": gap.source.value, "status": gap.status, "reason": gap.reason} for gap in gaps],
        "findings": [], "recommendations": [],
    }
