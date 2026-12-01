import unittest

from trade_marketing_agent.ga4_analysis import detect_anomalies


class GA4QualityTests(unittest.TestCase):
    def test_empty_success_is_not_unconfigured(self):
        report={"report":"meta_utm","status":"no_data","pagination_complete":True,"property_timezone":"Asia/Shanghai","metrics":[],"rows":[]}
        flags=detect_anomalies([report])
        self.assertTrue(any(f["code"]=="no_rows" for f in flags))
        self.assertFalse(any(f["code"]=="not_configured" for f in flags))

    def test_no_baseline_prediction(self):
        self.assertEqual(detect_anomalies([])[0]["code"],"baseline_not_verified")

    def test_invalid_metric_and_partial(self):
        report={"report":"daily","status":"partial","pagination_complete":False,"metrics":["engagementRate"],"rows":[{"metricValues":[{"value":"2"}]}]}
        codes={f["code"] for f in detect_anomalies([report])}
        self.assertTrue({"partial_rows","metric_invalid","timezone_unverified"}<=codes)

    def test_partial_event_inventory_no_absence_conclusion(self):
        report={"report":"event_inventory","status":"partial","pagination_complete":False,"metrics":[],"dimensions":["eventName"],"rows":[]}
        self.assertFalse(any(f["code"]=="event_not_observed" for f in detect_anomalies([report])))
