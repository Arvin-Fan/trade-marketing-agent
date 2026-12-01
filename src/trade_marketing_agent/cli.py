"""Command-line entry points for offline demos and read-only status checks."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from .analysis import audit_products
from .batch import load_snapshot
from .connectors import GA4Connector, MetaMarketingConnector, WordPressConnector
from .logging_setup import log_event
from .seo_audit import audit_html


def _status() -> int:
    statuses = [
        asdict(connector().status())
        for connector in (WordPressConnector, GA4Connector, MetaMarketingConnector)
    ]
    log_event("offline_status_checked")
    print(json.dumps({"mode": "offline", "sources": statuses}, ensure_ascii=False, indent=2))
    return 0


def _fixture_path() -> Path:
    candidates = (
        Path.cwd() / "examples" / "products.json",
        Path(__file__).resolve().parents[2] / "examples" / "products.json",
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("examples/products.json was not found. Run this command from the project checkout.")


def _audit(input_path: Path, output_path: Path, rules_path: Path | None = None) -> int:
    try:
        snapshot = load_snapshot(input_path)
        rules = json.loads(rules_path.read_text(encoding="utf-8")) if rules_path else None
        result = audit_products(snapshot, rules=rules)
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        print(f"error: could not audit {input_path}: {error}", file=sys.stderr)
        return 2
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"sample_count": result["sample_count"], "products_with_issues": result["summary"]["products_with_issues"], "output": str(output_path)}, ensure_ascii=False))
    return 0


def _seo(input_path: Path, output_path: Path, page_url: str | None) -> int:
    try:
        result = audit_html(input_path.read_text(encoding="utf-8"), page_url=page_url)
    except OSError as error:
        print(f"error: could not read {input_path}: {error}", file=sys.stderr)
        return 2
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"findings": len(result["findings"]), "output": str(output_path)}, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline-first B2B trade marketing analysis")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("status", help="Show connector status without network access")
    subparsers.add_parser("demo", help="Audit the bundled synthetic product fixture")
    audit = subparsers.add_parser("audit", help="Audit a local product snapshot")
    audit.add_argument("--input", type=Path, required=True, help="JSON snapshot with source, pagination and data fields")
    audit.add_argument("--output", type=Path, default=Path("reports/product-audit.json"))
    audit.add_argument("--rules", type=Path, help="Optional JSON rule overrides")
    seo = subparsers.add_parser("seo", help="Audit a local HTML page for SEO and citation-readiness signals")
    seo.add_argument("--input", type=Path, required=True)
    seo.add_argument("--url", dest="page_url")
    seo.add_argument("--output", type=Path, default=Path("reports/seo-audit.json"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command in (None, "status"):
        return _status()
    if args.command == "demo":
        return _audit(_fixture_path(), Path("reports/example-product-audit.json"))
    if args.command == "audit":
        return _audit(args.input, args.output, args.rules)
    if args.command == "seo":
        return _seo(args.input, args.output, args.page_url)
    raise AssertionError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
