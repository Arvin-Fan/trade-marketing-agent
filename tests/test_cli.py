import json
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from trade_marketing_agent.cli import main


class CliTests(unittest.TestCase):
    def test_status_is_offline(self):
        with patch("builtins.print") as printer:
            self.assertEqual(main(["status"]), 0)
        payload = json.loads(printer.call_args.args[0])
        self.assertEqual(payload["mode"], "offline")

    def test_audit_reads_local_fixture(self):
        fixture = Path(__file__).parents[1] / "examples" / "products.json"
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "audit.json"
            with patch("builtins.print"):
                self.assertEqual(main(["audit", "--input", str(fixture), "--output", str(output)]), 0)
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["sample_count"], 2)

    def test_invalid_json_returns_user_facing_error(self):
        invalid = Path(__file__).parents[1] / "examples" / "page.html"
        with tempfile.TemporaryDirectory():
            error_stream = StringIO()
            with patch("sys.stderr", error_stream):
                self.assertEqual(main(["audit", "--input", str(invalid)]), 2)
            self.assertIn("could not audit", error_stream.getvalue())


if __name__ == "__main__":
    unittest.main()
