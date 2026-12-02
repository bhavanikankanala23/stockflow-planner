import json
import unittest
from pathlib import Path

from quote_extractor import SupplierQuote
from run_workflow import plan_from_quote

ROOT = Path(__file__).resolve().parent


class QuoteWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.scenario = json.loads(
            (ROOT / "scenario_purchase.json").read_text(encoding="utf-8")
        )
        self.email = (ROOT / "supplier_email.txt").read_text(encoding="utf-8")
        self.quote = SupplierQuote(
            unit_cost_cents=125,
            minimum_order=100,
            lead_days=4,
            capacity=500,
            fixed_cost_cents=800,
            evidence=["The minimum order is 100 units."],
        )

    def run_quote(self, **changes):
        quote = self.quote.model_copy(update=changes)
        return plan_from_quote(
            self.scenario, quote, self.email, "SUPPLIER-DEMO"
        )

    def test_valid_quote_creates_purchase_order(self):
        result = self.run_quote()

        self.assertEqual(result["decision"], "draft_order")
        draft = result["draft"]
        self.assertEqual(draft["kind"], "purchase_order")
        self.assertEqual(draft["quantity"], 100)
        self.assertEqual(draft["cost_cents"], 13300)

    def test_missing_price_goes_to_review(self):
        result = self.run_quote(unit_cost_cents=None)

        self.assertEqual(result["decision"], "manual_review")
        self.assertIsNone(result["draft"])

    def test_evidence_must_appear_in_email(self):
        result = self.run_quote(evidence=["An invented sentence."])

        self.assertEqual(result["decision"], "manual_review")
        self.assertIsNone(result["draft"])

    def test_late_supplier_goes_to_review(self):
        result = self.run_quote(lead_days=8)

        self.assertEqual(result["decision"], "manual_review")
        self.assertIsNone(result["draft"])
        self.assertIn("misses_deadline", result["options"][0]["rejections"])


if __name__ == "__main__":
    unittest.main()