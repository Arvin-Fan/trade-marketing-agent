"""Offline GA4 report contracts. No network, credential loading, or auth flow."""
import os
from dataclasses import dataclass
from datetime import date
from enum import Enum

PROPERTY_ID = os.environ.get("GA4_PROPERTY_ID", "123456789")
COLLECTION_START = date(2020, 1, 1)
READONLY_SCOPE = "https://www.googleapis.com/auth/analytics.readonly"

class Availability(str, Enum):
    NOT_CONFIGURED = "not_configured"  # confirmed absent config, not an observed count
    NOT_VERIFIED = "not_verified"      # unable to inspect or insufficient evidence
    NO_DATA = "no_data"                # successful query, zero matching rows; not proof of no setup
    OBSERVED = "observed"
    PARTIAL = "partial"                # freshness, thresholds, pagination, etc.

@dataclass(frozen=True)
class MetricAvailability:
    status: Availability
    value: float | None = None
    reason: str = ""

    def __post_init__(self):
        if self.status in (Availability.NOT_CONFIGURED, Availability.NOT_VERIFIED, Availability.NO_DATA) and self.value is not None:
            raise ValueError("Unavailable values must remain None, never synthetic zero")

# Small independent queries avoid multiplying users/sessions across incompatible grains.
REPORTS = {
    "daily": (("date",), ("totalUsers", "activeUsers", "sessions", "screenPageViews", "engagedSessions", "userEngagementDuration", "engagementRate")),
    "traffic_sources": (("date", "sessionDefaultChannelGroup", "sessionSourceMedium"), ("sessions", "engagedSessions", "engagementRate")),
    "geography": (("date", "country", "region"), ("activeUsers", "sessions")),
    "pages": (("date", "pagePath"), ("screenPageViews", "activeUsers", "userEngagementDuration")),
    "product_pages": (("date", "pagePath"), ("screenPageViews", "activeUsers", "userEngagementDuration")),
    "category_pages": (("date", "pagePath"), ("screenPageViews", "activeUsers", "userEngagementDuration")),
    "landing_pages": (("date", "landingPage"), ("sessions", "engagedSessions", "engagementRate", "keyEvents")),
    "event_inventory": (("date", "eventName"), ("eventCount", "totalUsers")),
    "lead_events": (("date", "eventName"), ("eventCount", "totalUsers")),
    "meta_utm": (("date", "sessionSource", "sessionMedium", "sessionManualCampaignName", "sessionManualAdContent"),
                 ("sessions", "engagedSessions", "engagementRate", "keyEvents")),
}

def exact(field, value, match="EXACT"):
    return {"filter": {"fieldName": field, "stringFilter": {"matchType": match, "value": value}}}

def build_report_plan(name, start, end, *, property_id=PROPERTY_ID, limit=100, offset=0):
    if property_id != PROPERTY_ID:
        raise ValueError("Property outside the authorized preparation scope")
    if name not in REPORTS:
        raise ValueError("Unknown report contract")
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if first < COLLECTION_START or last < first or (last - first).days > 30:
        raise ValueError("Use a bounded window from collection start, at most 31 days")
    if type(limit) is not int or not 1 <= limit <= 1000 or type(offset) is not int or offset < 0:
        raise ValueError("Invalid bounded page parameters")
    dims, metrics = REPORTS[name]
    filters = [exact("hostName", os.environ.get("WORDPRESS_HOST", "example.com"))]
    if name == "product_pages":
        filters.append(exact("pagePath", "/product/", "BEGINS_WITH"))
    if name == "category_pages":
        filters.append(exact("pagePath", "/product-category/", "BEGINS_WITH"))
    if name == "lead_events":
        filters.append(exact("eventName", "generate_lead"))
    if name == "meta_utm":
        filters += [{"orGroup": {"expressions": [exact("sessionSource", source) for source in ("facebook", "instagram")]}},
                    exact("sessionMedium", "paid_social")]
    body = {"dimensions": [{"name": value} for value in dims],
            "metrics": [{"name": value} for value in metrics],
            "dateRanges": [{"startDate": start, "endDate": end}],
            "dimensionFilter": {"andGroup": {"expressions": filters}},
            "limit": str(limit), "offset": str(offset), "returnPropertyQuota": True,
            "orderBys": [{"dimension": {"dimensionName": name}} for name in dims]}
    return {"status": "draft_not_executed", "property": f"properties/{property_id}",
            "scope": READONLY_SCOPE, "semantic_operation": "read_only_report",
            "method": "POST", "endpoint": f"https://analyticsdata.googleapis.com/v1beta/properties/{property_id}:runReport",
            "requires_metadata_and_compatibility_check": True,
            "property_timezone": None, "timezone_status": "not_verified", "body": body}

def average_engagement_per_active_user(duration, active_users):
    if duration is None or active_users is None or active_users <= 0:
        return None
    if duration < 0:
        raise ValueError("Engagement duration cannot be negative")
    return duration / active_users
