from datetime import date
from io import StringIO
from pathlib import Path
import unittest

from capstone_tools.baselines import matched_retail, regression_scores, terminal_baseline, weekly_naive
from capstone_tools.usda_exports import csv_rows, profile, sha256
from p06_agentic_ai.procurement import Request, review
from p07_integrated_ai.contracts import Component


class ExportTests(unittest.TestCase):
    def test_dates_and_missing(self):
        result = profile(StringIO("report_date,commodity,price\n12/31/2024,Apple,\n2025-01-02,Apple,2\n"))
        self.assertEqual((result["first_date"], result["last_date"]), ("2024-12-31", "2025-01-02"))
        self.assertEqual(result["missing"]["price"], 1)

    def test_ragged_rows_rejected(self):
        with self.assertRaises(ValueError):
            list(csv_rows(StringIO("a,b\n1,2,3\n")))

    def test_matching_keeps_reporting_units_separate(self):
        rows = [{"week": "a", "unit": "lb", "organic": "Y", "price": "2"},
                {"week": "a", "unit": "lb", "organic": "N", "price": "1"},
                {"week": "a", "unit": "kg", "organic": "N", "price": "4"}]
        self.assertEqual(matched_retail(rows, ["week", "unit"], "price", "organic"), {("a", "lb"): 1.0})

    def test_weekly_baseline_handles_zero_and_gap(self):
        series = {date(2025, 1, 1): 0, date(2025, 1, 8): 1, date(2025, 1, 22): 2}
        self.assertEqual(list(weekly_naive(series)), [(date(2025, 1, 8), 1, 0)])

    def test_terminal_baseline_uses_past_only(self):
        base = {"commodity": "A", "location": "B", "package": "C"}
        rows = [base | {"report_date": day, "low_price": price} for day, price in
                [("2025-01-01", "1"), ("2025-01-02", "3"), ("2025-01-03", "100")]]
        result = terminal_baseline(rows, date(2025, 1, 2), date(2025, 1, 2))
        self.assertEqual(result["metrics"]["mae"], 2)
        self.assertIsNone(regression_scores([(1, 1)])["r_squared"])


class ProcurementTests(unittest.TestCase):
    def setUp(self):
        self.request = Request("produce", "district", "carton", date(2025, 1, 1))

    def test_failure_or_missing_data_escalates(self):
        class Empty:
            def lookup(self, request):
                return []

        class Unavailable:
            def lookup(self, request):
                raise OSError("unavailable")

        self.assertEqual(review(self.request, Empty()).reason, "no_fresh_comparable_quotes")
        self.assertEqual(review(self.request, Unavailable()).reason, "market_tool_failure")

    def test_invalid_request_skips_tool(self):
        request = Request("", "district", "carton", date(2025, 1, 1))
        self.assertEqual(review(request, None).reason, "invalid_request")

    def test_malformed_response_escalates(self):
        class Broken:
            def lookup(self, request):
                return [None]

        self.assertEqual(review(self.request, Broken()).reason, "invalid_market_response")


class ContractTests(unittest.TestCase):
    def test_verified_artifact_and_missing_component(self):
        path = Path(__file__).resolve()
        component = Component("test", "fixture", path.name, sha256(path))
        self.assertEqual(component.resolve(path.parent), path)
        self.assertIsNone(Component("P04", "forecast", None, None).resolve())
        with self.assertRaises(ValueError):
            Component("test", "fixture", path.name, "wrong").resolve(path.parent)
