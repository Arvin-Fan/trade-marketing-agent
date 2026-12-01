import json
import os
import tempfile
import unittest
from datetime import UTC, date, datetime
from pathlib import Path
from unittest.mock import patch

from trade_marketing_agent.analysis import analyze
from trade_marketing_agent.config import Settings
from trade_marketing_agent.connectors import (
    GA4Connector,
    LiveConnectionDisabled,
    MetaMarketingConnector,
    WordPressConnector,
)
from trade_marketing_agent.logging_setup import log_event
from trade_marketing_agent.models import MetricRecord, Source
from trade_marketing_agent.reporting import build_report


class FoundationTests(unittest.TestCase):
    def record(self, **kwargs):
        return MetricRecord(source=Source.META, day=date(2026, 10, 28),
            timezone="Asia/Shanghai", attribution="test fixture only",
            collected_at=datetime(2026, 10, 28, tzinfo=UTC), **kwargs)

    def test_connections_disabled_even_with_environment(self):
        with patch.dict(os.environ, {"META_ACCESS_TOKEN": "synthetic-test-value"}):
            for connector in (WordPressConnector(), GA4Connector(), MetaMarketingConnector()):
                self.assertEqual(connector.status().status, "not_connected")
                with self.assertRaises(LiveConnectionDisabled):
                    connector.read()

    def test_product_page_limits(self):
        self.assertEqual(WordPressConnector.product_page_params(2, 20), {"page": 2, "per_page": 20})
        for args in ((0, 20), (1, 21), (1, 0), (True, 20), (1, 1.5)):
            with self.assertRaises(ValueError):
                WordPressConnector.product_page_params(*args)
        with self.assertRaises(LiveConnectionDisabled):
            WordPressConnector().read_products()

    def test_ratios(self):
        metrics = analyze(self.record(impressions=1000, clicks=20, spend=10, currency="USD"))
        self.assertEqual(metrics["ctr_percent"], 2)
        self.assertEqual(metrics["cpc"], 0.5)
        self.assertEqual(metrics["cpm"], 10)

    def test_missing_and_zero_denominator(self):
        self.assertTrue(all(value is None for value in analyze(self.record()).values()))
        self.assertIsNone(analyze(self.record(clicks=0))["cpc"])
        self.assertIsNone(analyze(self.record(impressions=0, clicks=0))["ctr_percent"])

    def test_model_validation(self):
        for values in ({"clicks": -1}, {"clicks": 1.5}, {"spend": 10},
                       {"spend": float("nan"), "currency": "USD"}):
            with self.assertRaises(ValueError):
                self.record(**values)
        self.assertIsNone(json.loads(json.dumps(self.record().to_dict()))["conversions"])

    def test_period_reports_preserve_gaps(self):
        for period in ("daily", "weekly", "monthly"):
            report = build_report(period, date(2026, 10, 1), date(2026, 10, 31), [], [GA4Connector().status()])
            self.assertEqual(report["status"], "data_unavailable")
            self.assertEqual(report["data_gaps"][0]["status"], "not_connected")
            self.assertEqual(report["findings"], [])
        with self.assertRaises(ValueError):
            build_report("weekly", date(2026, 10, 1), date(2026, 10, 2), [self.record()], [])

    def test_environment_secrets_hidden(self):
        with patch.dict(os.environ, {"META_ACCESS_TOKEN": "synthetic-test-value"}):
            settings = Settings.from_env()
            self.assertEqual(settings.meta_access_token, "synthetic-test-value")
            self.assertNotIn("synthetic-test-value", repr(settings))

    def test_log_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            log_event("offline_status_checked", Path(folder))
            with self.assertRaises(ValueError):
                log_event("synthetic-secret", Path(folder))
            content = (Path(folder) / "agent.log").read_text(encoding="utf-8")
            self.assertIn("offline_status_checked", content)
            self.assertNotIn("synthetic-secret", content)

if __name__ == "__main__":
    unittest.main()
