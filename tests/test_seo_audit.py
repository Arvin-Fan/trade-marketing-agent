import unittest

from trade_marketing_agent.seo_audit import audit_html


class SeoAuditTests(unittest.TestCase):
    def test_finds_missing_page_signals(self):
        result = audit_html('<html><body><h1>Example</h1><img src="x.jpg"></body></html>', page_url="https://example.com/page")
        rule_ids = {item["rule_id"] for item in result["findings"]}
        self.assertIn("seo.meta_description.missing", rule_ids)
        self.assertIn("seo.images.alt_missing", rule_ids)
        self.assertIn("seo.schema.missing", rule_ids)

    def test_reads_schema_and_internal_link(self):
        html = '''<html><head><title>A useful product guide for buyers</title>
        <meta name="description" content="A factual guide for B2B buyers choosing this product and checking specifications.">
        <link rel="canonical" href="https://example.com/guide">
        <script type="application/ld+json">{"@type":"Product"}</script></head>
        <body><h1>Product guide</h1><h2>How do buyers choose?</h2><p>Answer.</p>
        <a href="/contact">Contact</a><img src="x.jpg" alt="Product diagram"></body></html>'''
        result = audit_html(html, page_url="https://example.com/guide")
        self.assertEqual(result["schema_types"], ["Product"])
        self.assertEqual(result["internal_link_count"], 1)
        self.assertEqual(result["missing_alt_count"], 0)


if __name__ == "__main__":
    unittest.main()
