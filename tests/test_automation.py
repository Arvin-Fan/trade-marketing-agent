import unittest
from unittest.mock import patch

from trade_marketing_agent.automation import run


class AutomationTests(unittest.TestCase):
    def test_default_is_safe_and_explicitly_unconfigured(self):
        with patch.dict("os.environ", {}, clear=True):
            result = run(dashboard_output="reports/test-dashboard.html")
        self.assertFalse(result["external_writes"])
        self.assertEqual(result["ga4"], "not_configured")
        self.assertEqual(result["meta"], "not_configured")

if __name__ == "__main__": unittest.main()
