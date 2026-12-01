import unittest
from unittest.mock import Mock

from trade_marketing_agent.meta_client import (
    MetaAPIError,
    MetaConfigurationError,
    MetaReader,
)
from trade_marketing_agent.meta_draft import create_draft


class TestMeta(unittest.TestCase):
    def test_missing_credentials(self):
        with self.assertRaises(MetaConfigurationError): MetaReader(access_token=None, account_id=None).validate()
    def test_account_validation(self):
        with self.assertRaises(MetaConfigurationError): MetaReader("x", "123").validate()
    def test_draft_is_local_and_unpublishable(self):
        d=create_draft("B2B pilot"); self.assertFalse(d["publishable"]); self.assertEqual(d["status"],"draft")
    def test_error_does_not_echo_token(self):
        token="SECRET_TOKEN"; s=Mock(); s.get.return_value.status_code=403
        try: MetaReader(token,"act_1",session=s)._get("/act_1")
        except MetaAPIError as e: self.assertNotIn(token,str(e))

if __name__ == "__main__": unittest.main()
