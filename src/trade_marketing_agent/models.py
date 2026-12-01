"""Common daily grain; None means unavailable, zero means observed zero."""
import math
from dataclasses import asdict, dataclass
from datetime import date, datetime
from enum import Enum


class Source(str, Enum):
    WORDPRESS = "wordpress"
    GA4 = "ga4"
    META = "meta"

@dataclass(frozen=True)
class DataGap:
    source: Source
    reason: str
    status: str = "not_connected"

@dataclass(frozen=True)
class MetricRecord:
    source: Source
    day: date
    timezone: str
    attribution: str
    collected_at: datetime
    country: str | None = None
    product_id: str | None = None
    landing_page: str | None = None
    campaign_id: str | None = None
    adset_id: str | None = None
    ad_id: str | None = None
    currency: str | None = None
    sessions: int | None = None
    engaged_sessions: int | None = None
    impressions: int | None = None
    clicks: int | None = None
    spend: float | None = None
    inquiries: int | None = None
    conversions: int | None = None
    revenue: float | None = None

    def __post_init__(self):
        if not self.timezone or not self.attribution:
            raise ValueError("Timezone and attribution are required")
        if self.collected_at.tzinfo is None:
            raise ValueError("collected_at must include timezone")
        for name in ("sessions", "engaged_sessions", "impressions", "clicks", "inquiries", "conversions"):
            value = getattr(self, name)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"{name} must be a nonnegative integer or None")
        for name in ("spend", "revenue"):
            value = getattr(self, name)
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
                raise ValueError(f"{name} must be finite and nonnegative or None")
        if (self.spend is not None or self.revenue is not None) and not self.currency:
            raise ValueError("Money requires a currency")

    def to_dict(self):
        result = asdict(self)
        result.update(source=self.source.value, day=self.day.isoformat(), collected_at=self.collected_at.isoformat())
        return result


@dataclass(frozen=True)
class ProductContent:
    """A product content snapshot, separate from traffic and conversion facts."""
    product_id: int
    name: str
    url: str | None
    product_type: str
    family: str
    categories: list[dict]
    description_text: str
    short_description_text: str
    attributes: list[dict]
    specification_rows: list[list[str]]
    images: list[dict]
    price: str | None
    currency: str | None
    source: str
    fetched_at: str
    page: int
    missing_fields: list[str]
