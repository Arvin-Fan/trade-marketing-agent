"""Load local JSON/CSV product inputs into the canonical audit snapshot."""
from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _json_cell(row: dict[str, str], key: str, default: Any):
    value = (row.get(key) or "").strip()
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError as error:
        raise ValueError(f"CSV column {key!r} must contain valid JSON") from error


def _csv_product(row: dict[str, str], line_number: int) -> dict[str, Any]:
    raw_id = (row.get("id") or "").strip()
    try:
        product_id: int | str = int(raw_id)
    except ValueError:
        if not raw_id:
            raise ValueError(f"CSV row {line_number} is missing id")
        product_id = raw_id
    prices = _json_cell(row, "prices_json", {})
    if not prices:
        prices = {
            "price": row.get("price", ""),
            "currency_code": row.get("currency_code") or row.get("currency", ""),
            "currency_minor_unit": int(row.get("currency_minor_unit") or 2),
        }
    product: dict[str, Any] = {
        "id": product_id,
        "name": row.get("name", ""),
        "permalink": row.get("permalink", ""),
        "type": row.get("type", "simple"),
        "description": row.get("description", ""),
        "short_description": row.get("short_description", ""),
        "prices": prices,
        "categories": _json_cell(row, "categories_json", []),
        "attributes": _json_cell(row, "attributes_json", []),
        "images": _json_cell(row, "images_json", []),
    }
    for key in ("technical_parameters", "specifications"):
        value = _json_cell(row, f"{key}_json", None)
        if value is not None:
            product[key] = value
    return product


def load_snapshot(path: Path) -> dict[str, Any]:
    """Load a canonical snapshot, a JSON product list, or a CSV product file."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as handle:
            products = [_csv_product(row, index) for index, row in enumerate(csv.DictReader(handle), start=2)]
        return {
            "source": f"local://{path.name}",
            "fetched_at": datetime.now(UTC).isoformat(),
            "status": 200,
            "pagination": {"page": 1, "per_page": len(products), "total": str(len(products)), "total_pages": "1"},
            "data": products,
        }
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        products = payload
        return {
            "source": f"local://{path.name}",
            "fetched_at": datetime.now(UTC).isoformat(),
            "status": 200,
            "pagination": {"page": 1, "per_page": len(products), "total": str(len(products)), "total_pages": "1"},
            "data": products,
        }
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise TypeError("Input must be a canonical snapshot object, a JSON product list, or a CSV file")
    return payload
