import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from menzely.render import account_page
from menzely.catalog import STARTER_PROPERTIES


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

    def test_no_unverified_starter_cards_are_published(self):
        self.assertEqual(STARTER_PROPERTIES, [])


if __name__ == "__main__":
    unittest.main()
