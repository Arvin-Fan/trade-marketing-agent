import csv
import json
import tempfile
import unittest
from pathlib import Path

from trade_marketing_agent.analysis import audit_products
from trade_marketing_agent.batch import load_snapshot
from trade_marketing_agent.cli import main


class BatchTests(unittest.TestCase):
    def test_csv_loader_and_parameter_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "products.csv"
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=["id", "name", "description", "price", "currency_code", "attributes_json"])
                writer.writeheader()
                writer.writerow({"id": "1", "name": "Test Motor", "description": "Verified 100W motor for quotation", "price": "1000", "currency_code": "USD", "attributes_json": json.dumps([{"name": "Power", "terms": [{"name": "100W"}]}])})
            snapshot = load_snapshot(path)
            result = audit_products(snapshot)
            item = result["products"][0]
            self.assertEqual(item["protected_parameters"]["attributes"][0]["terms"][0]["name"], "100W")
            self.assertIn("parameter_protection", item)

    def test_json_list_loader(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "products.json"
            path.write_text(json.dumps([{"id": 1, "name": "Example", "description": ""}]), encoding="utf-8")
            snapshot = load_snapshot(path)
            self.assertEqual(snapshot["pagination"]["total"], "1")

    def test_cli_accepts_rules(self):
        fixture = Path(__file__).parents[1] / "examples" / "products.csv"
        rules = Path(__file__).parents[1] / "examples" / "rules.json"
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "audit.json"
            self.assertEqual(main(["audit", "--input", str(fixture), "--rules", str(rules), "--output", str(output)]), 0)
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(report["rules"]["title_short_characters"], 12)
            self.assertIn("summary", report)
