import tempfile
import unittest
from pathlib import Path

from trade_marketing_agent.dashboard import build_dashboard


class DashboardTests(unittest.TestCase):
    def test_dashboard_preserves_missing_state(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "dashboard.html"
            build_dashboard(Path(d) / "data", out)
            text = out.read_text(encoding="utf-8")
            self.assertIn("not_connected", text)
            self.assertIn("不连接账户", text)

if __name__ == "__main__":
    unittest.main()
