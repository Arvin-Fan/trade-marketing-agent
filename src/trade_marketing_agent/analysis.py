"""Derived ratios from one record; no cross-source attribution merging."""
from .models import MetricRecord


def ratio(numerator, denominator, scale=1):
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator * scale

def analyze(record: MetricRecord):
    return {
        "ctr_percent": ratio(record.clicks, record.impressions, 100),
        "cpc": ratio(record.spend, record.clicks),
        "cpm": ratio(record.spend, record.impressions, 1000),
        "engagement_rate": ratio(record.engaged_sessions, record.sessions),
    }


# Content audit heuristics are review aids, never conversion/performance predictions.
import re
from collections import Counter
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from html import unescape
from html.parser import HTMLParser

from .models import ProductContent

DEFAULT_RULES = {
    "short_description_words": 80,
    "near_duplicate_ratio": 0.92,
    "title_short_characters": 10,
    "description_short_words": 80,
}


def _rules(overrides=None):
    values = dict(DEFAULT_RULES)
    for key, value in (overrides or {}).items():
        if key not in values:
            continue
        if type(value) not in (int, float) or value < 0:
            raise ValueError(f"Rule {key} must be a nonnegative number")
        values[key] = value
    if values["near_duplicate_ratio"] > 1:
        raise ValueError("near_duplicate_ratio must be <= 1")
    return values


def _protected_parameters(raw):
    """Return a lossless, read-only view of technical fields from the input row."""
    fields = ("attributes", "technical_parameters", "specifications", "prices")
    return {key: raw[key] for key in fields if key in raw}


class ContentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.rows, self.row, self.cell = [], [], None, None
        self.skip = 0
        self.inline_images = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "tr":
            self.row = []
        if tag in ("td", "th") and self.row is not None:
            self.cell = []
        if tag == "img":
            self.inline_images += 1
        self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.row is not None:
            if any(self.row):
                self.rows.append(self.row)
            self.row = None
        self.parts.append(" ")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)
            if self.cell is not None:
                self.cell.append(data)

    @property
    def text(self):
        return " ".join(" ".join(self.parts).split())

def plain(value):
    parser = ContentParser()
    parser.feed(value or "")
    return parser.text

def classify_product(product):
    # Taxonomy takes precedence; descriptions can mention compatible motors/props.
    cats = " ".join(c.get("name", "") + " " + c.get("slug", "") for c in product.get("categories", [])).lower()
    title = unescape(product.get("name", "")).lower()
    if "propeller" in cats or "props" in cats or re.search(r"\bprop\b", cats):
        return "propeller"
    if "motor" in cats:
        return "motor"
    if "esc" in cats:
        return "esc"
    if "batter" in cats:
        return "battery"
    if "propeller" in title or re.search(r"\bprop\b", title):
        return "propeller"
    if "motor" in title:
        return "motor"
    return "other_uav_accessory"

def normalize_product(raw, snapshot):
    parser = ContentParser()
    parser.feed(raw.get("description") or "")
    prices = raw.get("prices") or {}
    price = None
    if prices.get("price") not in (None, "") and type(prices.get("currency_minor_unit")) is int:
        try:
            amount = Decimal(prices["price"]) / (Decimal(10) ** prices["currency_minor_unit"])
            if amount.is_finite() and amount >= 0:
                price = str(amount)
        except (InvalidOperation, TypeError):
            pass
    missing = []
    for field in ("name", "permalink", "categories", "images", "attributes"):
        if not raw.get(field):
            missing.append(field)
    if not parser.text:
        missing.append("description_text")
    if not plain(raw.get("short_description")):
        missing.append("short_description_text")
    if price is None:
        missing.append("price")
    if not prices.get("currency_code"):
        missing.append("currency")
    if not parser.rows:
        missing.append("html_specification_table")
    return ProductContent(
        product_id=raw["id"], name=unescape(raw.get("name") or ""),
        url=raw.get("permalink"), product_type=raw.get("type") or "missing",
        family=classify_product(raw), categories=raw.get("categories") or [],
        description_text=parser.text, short_description_text=plain(raw.get("short_description")),
        attributes=raw.get("attributes") or [], specification_rows=parser.rows,
        images=[{k: image.get(k) for k in ("id", "src", "name", "alt")} for image in raw.get("images", [])],
        price=price, currency=prices.get("currency_code"), source=snapshot["source"],
        fetched_at=snapshot["fetched_at"], page=snapshot["pagination"]["page"], missing_fields=missing)

def audit_products(snapshot, rules=None):
    rules = _rules(rules)
    products = [normalize_product(raw, snapshot) for raw in snapshot["data"]]
    audits = []
    for index, product in enumerate(products):
        issues, risks = [], []
        words = len(product.description_text.split())
        # Explicit, configurable-in-code screening thresholds, not SEO ranking rules.
        if len(product.name) < rules["title_short_characters"]:
            issues.append("title_short_under_threshold")
        if words < rules["description_short_words"]:
            issues.append("description_short_under_threshold")
        if not product.description_text:
            issues.append("description_text_missing_images_may_contain_specs")
        if not product.attributes and not product.specification_rows:
            issues.append("structured_parameters_missing")
        if not product.images:
            issues.append("product_images_missing")
        if not product.url:
            issues.append("product_url_missing")
        if not product.name:
            issues.append("product_title_missing")
        if not product.categories:
            issues.append("categories_missing")
        if product.price is None:
            issues.append("price_missing_not_necessarily_invalid_for_oem")
        duplicate_ids = [p.product_id for n, p in enumerate(products)
                         if n != index and product.description_text and p.description_text == product.description_text]
        near_ids = [p.product_id for n, p in enumerate(products)
                    if n != index and min(len(product.description_text), len(p.description_text)) >= 200
                    and product.description_text != p.description_text
                    and SequenceMatcher(None, product.description_text.lower(), p.description_text.lower(), autojunk=False).ratio() >= rules["near_duplicate_ratio"]]
        if duplicate_ids:
            issues.append("exact_duplicate_description")
        if near_ids:
            issues.append("near_duplicate_description_92_percent")
        if "matt" in product.name.lower() and "high gloss" in product.description_text.lower():
            risks.append("matt_title_vs_high_gloss_description")
        title_amp = re.findall(r"\b(\d+)a\b", product.name.lower())
        url_amp = re.findall(r"(?:^|[-/])(\d+)a(?:-|$)", product.url or "")
        if title_amp and url_amp and title_amp != url_amp:
            risks.append("current_rating_title_url_conflict")
        if product.family == "propeller" and "gas engines" in product.description_text.lower():
            risks.append("gas_engine_claim_requires_uav_compatibility_review")
        for image in product.images:
            alt = unescape(image.get("alt") or image.get("name") or "").lower()
            if not alt:
                risks.append("image_metadata_missing")
            elif product.family == "propeller" and ("battery" in alt or "esc" in alt):
                risks.append("image_metadata_family_conflict")
        # No visual matching is claimed without examining actual image pixels.
        image_review = "metadata_only_visual_match_unverified"
        ready = (not set(issues).difference({"near_duplicate_description_92_percent"}) and not risks and bool(product.specification_rows)
                 and any(term in product.description_text.lower() for term in ("quotation", "b2b", "purchase quantity")))
        audits.append({"product": asdict(product), "description_words": words,
                       "issues": issues, "risks": sorted(set(risks)),
                       "exact_duplicate_ids": duplicate_ids, "near_duplicate_ids": near_ids,
                       "protected_parameters": _protected_parameters(snapshot["data"][index]),
                       "parameter_protection": "preserved_from_input; optimization_must_not_overwrite",
                       "image_review": image_review,
                       "landing_status": "content_candidate_pending_frontend_review" if ready else "optimize_or_review_first"})
    categories = Counter(c["name"] for p in products for c in p.categories)
    issue_counts = Counter(issue for item in audits for issue in item["issues"])
    risk_counts = Counter(risk for item in audits for risk in item["risks"])
    return {"source": snapshot["source"], "fetched_at": snapshot["fetched_at"],
            "pagination": snapshot["pagination"], "sample_count": len(products),
            "family_counts": dict(Counter(p.family for p in products)),
            "sample_category_counts_nonexclusive": dict(categories),
            "summary": {"products_with_issues": sum(bool(item["issues"]) for item in audits),
                        "products_with_risks": sum(bool(item["risks"]) for item in audits),
                        "issue_counts": dict(issue_counts), "risk_counts": dict(risk_counts)},
            "rules": {**rules, "short_description_words": rules["short_description_words"],
                      "image_pixels_inspected": False},
            "products": audits}
