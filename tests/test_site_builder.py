import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from menzely.feed import extract_field, infer_category, normalize_price, property_code
from menzely.catalog import SOURCED_PROPERTIES
from menzely.render import (
    account_page,
    add_property_page,
    generate_site,
    property_card,
    property_page,
    home_page,
)


class FeedParsingTests(unittest.TestCase):
    def test_price_with_arabic_label(self):
        text = "النوع: فيلا\nالسعر: 12,500,000 جنيه\nالمساحة: 400 متر"
        self.assertEqual(normalize_price(text), "12,500,000 جنيه")

    def test_price_value_on_following_line(self):
        text = "النوع: شقة\nالسعر:\n8,750,000 جنيه مصري\nالمساحة: 200 متر"
        self.assertEqual(normalize_price(text), "8,750,000 جنيه مصري")

    def test_price_without_colon(self):
        text = "السعر 8,750,000 جنيه مصري\nالمنطقة: الشيخ زايد"
        self.assertEqual(normalize_price(text), "8,750,000 جنيه مصري")

    def test_missing_price_is_not_invented(self):
        self.assertEqual(normalize_price("شقة في القاهرة الجديدة\nالمساحة: 150 متر"), "")

    def test_category_inference(self):
        self.assertEqual(infer_category("فيلا للبيع", "فيلا", [], ""), "فلل")
        self.assertEqual(infer_category("قطعة أرض", "أرض سكنية", [], ""), "أراضي")

    def test_fields(self):
        self.assertEqual(extract_field("المساحة: 250 متر\nالغرف: 3", ["المساحة"]), "250 متر")

    def test_property_reference_is_stable(self):
        self.assertEqual(property_code("blogger-post-123"), property_code("blogger-post-123"))
        self.assertTrue(property_code("blogger-post-123").startswith("MZ-"))
        self.assertEqual(len(property_code("blogger-post-123")), 11)



class FirestoreRulesTests(unittest.TestCase):
    def test_property_lead_rules_require_auth_and_private_admin_access(self):
        rules = (ROOT / "firestore.rules").read_text(encoding="utf-8")
        start = rules.index("match /propertyLeads/{leadId}")
        block = rules[start:rules.index("// All other collections", start)]
        self.assertIn("allow create: if signedIn()", block)
        self.assertIn("allow get, list: if isAdmin()", block)
        self.assertIn("leadCode.size() == 11", block)
        self.assertIn("propertyCode.size() == 11", block)
        self.assertIn("request.resource.data.createdAt == request.time", block)
        self.assertNotRegex(block, r"matches\('[^'\n]*\n\s*}\s*}\s*\)")
        self.assertIn("allow delete: if false", block)


SAMPLE_PROPERTY = {
    "id": "test-property-001",
    "slug": "test-property-001",
    "title": "عقار اختبار",
    "title_en": "Test property",
    "category": "فلل",
    "type": "فيلا",
    "country": "مصر",
    "country_code": "EG",
    "location": "الشيخ زايد - الجيزة",
    "price": "",
    "area": "400 م²",
    "rooms": "5 غرف",
    "baths": "3 حمامات",
    "status": "للبيع",
    "description": "بيانات اختبار آلية فقط وليست إعلانًا منشورًا.",
    "images": [],
    "contact": "201000000000",
    "maps": "",
    "starter_card": False,
    "source_name": "Bayut",
    "source_url": "https://www.bayut.eg/en/property/details-504558375.html",
    "source_ref": "N_1427",
    "source_published": "9 ديسمبر 2026",
    "source_checked": "11 ديسمبر 2026",
    "image_is_illustrative": True,
}


class RenderingTests(unittest.TestCase):
    def test_card_shows_real_price_and_property_code(self):
        post = dict(SAMPLE_PROPERTY)
        post["price"] = "12,500,000 جنيه"
        card = property_card(post)
        self.assertIn("property-price", card)
        self.assertIn("12,500,000 جنيه", card)
        self.assertIn("MZ-", card)
        self.assertIn("data-favorite", card)

    def test_unknown_price_is_labelled_without_contact_for_price(self):
        card = property_card(SAMPLE_PROPERTY)
        self.assertIn("راجع تفاصيل الإعلان", card)
        self.assertNotIn("السعر عند التواصل", card)
        self.assertNotIn("تواصل لمعرفة السعر", card)

    def test_detail_page_uses_shared_assets_and_lead_form(self):
        post = dict(SAMPLE_PROPERTY)
        post["price"] = "12,500,000 جنيه"
        detail = property_page(post)
        self.assertIn("12,500,000 جنيه", detail)
        self.assertIn('id="property-lead-form"', detail)
        self.assertIn("lead-consent", detail)
        self.assertIn("firebase-client.js", detail)
        self.assertIn("assets/css/site.css", detail)
        self.assertIn("assets/js/site.js", detail)
        self.assertIn("MZ-", detail)
        self.assertNotIn("source-panel", detail)
        self.assertNotIn("راجع الإعلان الأصلي", detail)
        self.assertNotIn("مرجع المصدر", detail)
        self.assertIn("الصورة المعروضة صورة استرشادية", detail)

    def test_sourced_card_hides_competitor_name_and_uses_realistic_photo(self):
        card = property_card(SOURCED_PROPERTIES[0])
        self.assertNotIn("المصدر: Bayut", card)
        self.assertNotIn("Bayut", card.split("</article>")[0].split('data-search=')[0])
        self.assertIn("صورة استرشادية", card)
        self.assertIn("images.unsplash.com", card)
        self.assertIn("6,700,000 جنيه", card)

    def test_account_page_includes_firebase(self):
        page = account_page()
        self.assertIn("firebase-client.js", page)
        self.assertIn('id="login-form"', page)
        self.assertIn('id="register-form"', page)
        self.assertIn('id="reset-password"', page)

    def test_add_property_has_structured_form_and_whatsapp_button(self):
        page = add_property_page()
        self.assertIn('id="add-property-form"', page)
        self.assertIn('class="whatsapp-float"', page)
        self.assertIn('id="owner-property-price"', page)
        self.assertNotIn("firebase-client.js", page)

    def test_new_home_skin_uses_existing_live_catalogue_and_existing_routes(self):
        post = dict(SAMPLE_PROPERTY)
        post["price"] = "12,500,000 جنيه"
        home = home_page([post])
        self.assertIn('id="property-search"', home)
        self.assertIn('class="country-filter"', home)
        self.assertIn('class="property-grid"', home)
        self.assertIn("عقار اختبار", home)
        self.assertIn("12,500,000 جنيه", home)
        self.assertNotIn("فيلا مميزة في الشيخ زايد", home)
        self.assertNotIn("شقة فاخرة في مدينة نصر", home)
        self.assertIn('href="https://ha0580389-create.github.io/my-house/account.html"', home)
        self.assertIn('href="https://ha0580389-create.github.io/my-house/add-property.html"', home)
        self.assertIn('class="home-trust-strip"', home)
        self.assertNotIn('market-source-grid', home)
        self.assertNotIn('دوبيزل مصر (OLX)', home)
        self.assertNotIn('المصدر:', home)

    def test_generated_detail_page_has_same_site_template(self):
        post = dict(SAMPLE_PROPERTY)
        post["price"] = "5,000,000 جنيه"
        with tempfile.TemporaryDirectory() as directory:
            generate_site([post], directory)
            root = Path(directory)
            home = (root / "index.html").read_text(encoding="utf-8")
            detail = (root / "properties" / (post["slug"] + ".html")).read_text(encoding="utf-8")
            self.assertIn("assets/css/site.css", home)
            self.assertIn("assets/css/site.css", detail)
            self.assertIn("assets/js/site.js", home)
            self.assertIn("assets/js/site.js", detail)
            self.assertIn("5,000,000 جنيه", detail)


if __name__ == "__main__":
    unittest.main()
