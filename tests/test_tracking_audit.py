import unittest

from trade_marketing_agent.tracking_audit import inspect_html


class TrackingAuditTests(unittest.TestCase):
    def test_dns_hint_is_not_loader(self):
        data = inspect_html('<link rel="dns-prefetch" href="//www.googletagmanager.com">')
        self.assertEqual(len(data["google_resource_hints"]), 1)
        self.assertEqual(data["google_loader_elements"], [])
        self.assertEqual(data["script_ids"]["ga4"], [])

    def test_gtag_and_duplicate_config(self):
        data = inspect_html("""<script src="https://www.googletagmanager.com/gtag/js?id=G-TEST123456"></script>
        <script>gtag('config','G-TEST123456');gtag('config','G-TEST123456');</script>""")
        self.assertEqual(data["script_ids"]["ga4"], ["G-TEST123456"])
        self.assertEqual(data["gtag_config_counts"]["G-TEST123456"], 2)
        self.assertEqual(len(data["google_loader_elements"]), 1)

    def test_comment_and_text_not_executed_code(self):
        data = inspect_html('<!-- retired G-TEST123456 --><p>G-TEST123456</p>')
        self.assertEqual(data["comment_ids"]["ga4"], ["G-TEST123456"])
        self.assertEqual(data["script_ids"]["ga4"], [])

    def test_gtm_script_and_noscript(self):
        data = inspect_html("""<script>load('https://www.googletagmanager.com/gtm.js?id=GTM-TEST123');</script>
        <noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-TEST123"></iframe></noscript>""")
        self.assertEqual(data["script_ids"]["gtm"], ["GTM-TEST123"])
        self.assertEqual(len(data["gtm_iframes"]), 1)

    def test_delayed_source_does_not_imply_execution(self):
        data = inspect_html('<script type="text/plain" data-src="https://www.googletagmanager.com/gtag/js?id=G-TEST123456"></script>')
        self.assertTrue(data["google_loader_elements"][0]["delayed_or_inert"])
        self.assertFalse(data["runtime_checked"])

    def test_other_analytics_and_consent_not_ga4(self):
        data = inspect_html('<script src="/wp-content/plugins/wp-statistics/tracker.js"></script><script id="mz-cookie-consent-js">window.gbtCookieConsent={};</script>')
        self.assertTrue(data["other_analytics_markers"]["wp_statistics"])
        self.assertTrue(data["cookie_consent_markers"]["theme_cookie_consent"])
        self.assertEqual(data["script_ids"]["ga4"], [])

if __name__ == "__main__":
    unittest.main()
