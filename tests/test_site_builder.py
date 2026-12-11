import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from menzely.feed import extract_field, infer_category, normalize_price
from menzely.catalog import STARTER_PROPERTIES
from menzely.render import property_card, property_page


class FeedParsingTests(unittest.TestCase):
    def test_price_with_arabic_label(self):
        text = "النوع: فيلا\nالسعر: 12,500,000 جنيه\nالمساحة: 400 متر"
        self.assertEqual(normalize_price(text), "12,500,000 جنيه")

    def test_price_without_colon(self):
        text = "السعر 8,750,000 جنيه مصري\nالمنطقة: الشيخ زايد"
        self.assertEqual(normalize_price(text), "8,750,000 جنيه مصري")

    def test_category_inference(self):
        self.assertEqual(infer_category("فيلا للبيع", "فيلا", [], ""), "فلل")
        self.assertEqual(infer_category("قطعة أرض", "أرض سكنية", [], ""), "أراضي")

    def test_fields(self):
        self.assertEqual(extract_field("المساحة: 250 متر\nالغرف: 3", ["المساحة"]), "250 متر")


class RenderingTests(unittest.TestCase):
    def test_card_always_has_visible_price(self):
        card = property_card(STARTER_PROPERTIES[0])
        self.assertIn("property-price", card)
        self.assertIn("السعر عند التواصل", card)

    def test_real_price_is_rendered(self):
        post = dict(STARTER_PROPERTIES[0])
        post["price"] = "12,500,000 جنيه"
        card = property_card(post)
        self.assertIn("12,500,000 جنيه", card)
        detail = property_page(post)
        self.assertIn("12,500,000 جنيه", detail)

    def test_card_uses_stable_property_identifier(self):
        card = property_card(STARTER_PROPERTIES[0])
        self.assertIn('data-property-card', card)
        self.assertIn('data-property-id="villa-zayed-card"', card)


if __name__ == "__main__":
    unittest.main()
