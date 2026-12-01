import tempfile
import unittest
from pathlib import Path

from trade_marketing_agent.ga4_daily import run_daily, write_daily_report


class FakeClient:
    def __init__(self): self.calls=[]
    def read(self, name, start, end, **kwargs):
        self.calls.append(name)
        return {"report":name,"start":start,"end":end,"status":"no_data",
                "rows_read":0,"row_count":0,"pagination_complete":True,
                "dimensions":[],"metrics":[],"rows":[],"property_timezone":"Asia/Shanghai"}

class DailyTests(unittest.TestCase):
    def test_deduplicates_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            data=Path(d)/"data"; manifest=data/"manifest.json"
            c=FakeClient(); first=run_daily(c,"2026-10-29",data_dir=data,manifest_path=manifest)
            second=run_daily(c,"2026-10-29",data_dir=data,manifest_path=manifest)
            self.assertEqual(len(first["snapshots"]),9)
            self.assertEqual(len(second["snapshots"]),0)
            self.assertEqual(len(second["skipped"]),9)
    def test_report_marks_missing_conversion(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"daily.md"
            write_daily_report({"date":"2026-10-29","snapshots":[],"errors":{},"skipped":[]},out)
            self.assertIn("form_start",out.read_text(encoding="utf-8"))

if __name__ == "__main__": unittest.main()
