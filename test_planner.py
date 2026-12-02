import json
from pathlib import Path
import unittest

from planner import plan


class PlannerEvaluation(unittest.TestCase):
    def setUp(self):
        self.scenario = json.loads(Path(__file__).with_name("scenario.json").read_text())

    def test_transfer_keeps_donor_safety_stock(self):
        result = plan(self.scenario)
        draft = result["draft"]
        self.assertEqual(result["shortfall"], 60)
        self.assertEqual((draft["kind"], draft["source"], draft["quantity"]),
                         ("transfer_order", "ATL", 60))
        self.assertEqual(draft["cost_cents"], 5900)
        self.assertEqual(draft["status"], "pending_review")
        options = {option["source"]: option for option in result["options"]}
        self.assertEqual(options["BOS"]["rejections"], ["insufficient_capacity"])
        self.assertEqual(options["SUPPLIER-B"]["rejections"], ["misses_deadline"])

    def test_purchase_fallback_applies_minimum_order(self):
        self.scenario["transfer_sources"] = []
        draft = plan(self.scenario)["draft"]
        self.assertEqual((draft["kind"], draft["source"], draft["quantity"]),
                         ("purchase_order", "SUPPLIER-A", 100))
        self.assertEqual(draft["cost_cents"], 13300)

    def test_manual_review_when_no_option_meets_deadline(self):
        self.scenario["due_in_days"] = 0
        result = plan(self.scenario)
        self.assertEqual(result["decision"], "manual_review")
        self.assertIsNone(result["draft"])

    def test_no_order_when_supply_covers_demand_and_buffer(self):
        self.scenario["destination"]["inbound_by_due"] = 70
        self.assertEqual(plan(self.scenario)["decision"], "no_action")

    def test_identical_retry_returns_same_draft_id(self):
        first = plan(self.scenario)["draft"]["draft_id"]
        self.scenario["transfer_sources"].reverse()
        self.assertEqual(first, plan(self.scenario)["draft"]["draft_id"])
        self.scenario["id"] = "different-request"
        self.assertNotEqual(first, plan(self.scenario)["draft"]["draft_id"])

    def test_negative_inventory_is_invalid(self):
        self.scenario["destination"]["on_hand"] = -1
        with self.assertRaisesRegex(ValueError, "on_hand"):
            plan(self.scenario)


if __name__ == "__main__":
    unittest.main()
