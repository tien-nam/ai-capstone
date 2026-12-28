import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from filter_corpus import exclusion


class QualityFilterTests(unittest.TestCase):
    def test_leading_table_note_with_source(self):
        self.assertEqual(exclusion("F = Forecast. Source: USDA."),
                         "leading_table_note_with_source")

    def test_table_cells(self):
        self.assertEqual(exclusion("Dry peas 1.33 1.17 1.51 1.55 1.57 -1"),
                         "six_consecutive_numeric_cells")

    def test_narrative_with_source_reference_and_numbers(self):
        self.assertIsNone(exclusion("Exports increased by 12.5 percent in 2025. Source: USDA."))

    def test_definition_without_source(self):
        self.assertIsNone(exclusion("FOB = Free-on-board. Prices rose the following week."))
