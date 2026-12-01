import unittest

from trade_marketing_agent.meta_client import MetaConfigurationError, MetaReader
from trade_marketing_agent.meta_draft import create_draft


class Smoke(unittest.TestCase):
    def test_draft(self): self.assertFalse(create_draft()['publishable'])
    def test_missing_meta(self):
        with self.assertRaises(MetaConfigurationError): MetaReader().validate()
