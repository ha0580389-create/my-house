import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from menzely.render import account_page
from menzely.catalog import SOURCED_PROPERTIES


class AccountDashboardTests(unittest.TestCase):
    def test_signed_in_dashboard_and_guest_forms_are_both_rendered(self):
        html = account_page()
        self.assertIn('id="auth-entry"', html)
        self.assertIn('id="login-form"', html)
        self.assertIn('id="register-form"', html)
        self.assertIn('id="account-dashboard"', html)
        self.assertIn('id="account-profile-form"', html)
        self.assertIn('id="change-password-form"', html)
        self.assertIn('id="account-logout"', html)

    def test_dashboard_has_buyer_and_seller_account_types(self):
        html = account_page()
        self.assertIn('value="buyer"', html)
        self.assertIn('value="owner"', html)
        self.assertIn('value="broker"', html)

    def test_market_catalogue_contains_real_source_references(self):
        self.assertGreaterEqual(len(SOURCED_PROPERTIES), 10)
        for item in SOURCED_PROPERTIES:
            self.assertTrue(item["source_url"].startswith("https://"))
            self.assertTrue(item["source_name"])
            self.assertTrue(item["source_ref"])
            self.assertTrue(item["price"])
            self.assertEqual(item["contact"], "201016961083")
            self.assertTrue(item["image_is_illustrative"])


if __name__ == "__main__":
    unittest.main()
