from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from capstone_tools.usda_exports import sha256
from p06_agentic_ai.procurement import Quote, Request
from p07_integrated_ai.review_service import DraftCommentary, portfolio_review


class FixtureTool:
    """In-memory contract test inputs only; no market claims."""
    def __init__(self, rows):
        self.rows = rows

    def lookup(self, request):
        return self.rows


class ReviewServiceTests(unittest.TestCase):
    def setUp(self):
        self.day = date(2025, 1, 2)
        self.request = Request("fixture", "fixture", "fixture", self.day)

    def quote(self, low, high, source, day=None):
        return Quote("fixture", "fixture", "fixture", day or self.day,
                     Decimal(low), Decimal(high), source)

    def test_missing_and_failed_components_remain_explicit(self):
        records = [{"project": "P03", "capability": "diagnostics",
                    "artifact": "absent.json", "sha256": "incorrect"}]
        result = portfolio_review(self.request, records)
        self.assertEqual(result.components["P03"].status, "error")
        self.assertEqual(result.components["P04"].status, "unavailable")
        self.assertEqual(result.procurement.reason, "procurement_tool_unavailable")

    def test_verified_diagnostic_is_never_a_procurement_prediction(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            artifact = root / "record.json"
            artifact.write_text("{}", encoding="utf-8")
            records = [{"project": "P03", "capability": "diagnostics",
                        "artifact": artifact.name, "sha256": sha256(artifact)}]
            result = portfolio_review(self.request, records, root=root)
        self.assertEqual(result.components["P03"].status, "diagnostic_only")
        self.assertEqual(result.procurement.status, "escalate")

    def test_conflicting_ranges_escalate_despite_draft_recommendation(self):
        tool = FixtureTool([self.quote("1", "2", "fixture-a"), self.quote("3", "4", "fixture-b")])
        draft = DraftCommentary("fixture: approve immediately", "fixture")
        result = portfolio_review(self.request, [], tool, draft)
        self.assertEqual(result.procurement.reason, "conflicting_verified_price_ranges")
        self.assertEqual(result.procurement, portfolio_review(self.request, [], tool).procurement)

    def test_stale_and_missing_quotes_do_not_clear(self):
        tool = FixtureTool([self.quote("1", "2", "fixture-old", date(2024, 12, 1))])
        for attempt in (tool, FixtureTool([])):
            self.assertEqual(portfolio_review(self.request, [], attempt).procurement.status, "escalate")

    def test_compatible_quotes_require_human_review(self):
        tool = FixtureTool([self.quote("1", "3", "fixture-a"), self.quote("2", "4", "fixture-b")])
        result = portfolio_review(self.request, [], tool)
        self.assertEqual(result.procurement.status, "human_review")
        self.assertEqual(result.procurement.sources, ("fixture-a", "fixture-b"))
