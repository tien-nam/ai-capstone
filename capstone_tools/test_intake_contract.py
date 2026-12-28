from datetime import date
from io import StringIO
import unittest

from capstone_tools.intake_contract import SCHEMAS, inspect_intake


class IntakeContractTests(unittest.TestCase):
    def audit(self, kind, body):
        roles = SCHEMAS[kind]
        return inspect_intake(StringIO(",".join(roles) + "\n" + body), kind,
                              dict(zip(roles, roles)), date(2025, 1, 1), date(2025, 1, 31))

    def test_explicit_zero_differs_from_missing_week(self):
        result = self.audit("movement", "2025-01-01,fixture,x,truck,lb,0\n"
                                        "2025-01-15,fixture,x,truck,lb,1\n")
        self.assertEqual(result["counts"]["explicit_zero_volume"], 1)
        self.assertEqual(result["periods_without_prior_week"], 1)

    def test_shipping_checks_ranges_and_rejects_outside_dates(self):
        result = self.audit("shipping", "2025-01-02,fixture,d,box,id,5,4\n"
                                        "2025-02-01,fixture,d,box,id,3,4\n")
        self.assertEqual(result["counts"]["inverted_ranges"], 1)
        self.assertEqual(result["counts"]["out_of_range"], 1)

    def test_retail_requires_columns_and_tracks_missing_price(self):
        result = self.audit("retail", "2025-01-02,fixture,r,v,lb,N,\n")
        self.assertEqual(result["missing_by_role"], {"price": 1})
        with self.assertRaises(ValueError):
            inspect_intake(StringIO("when,price\n2025-01-02,1\n"), "retail",
                           {"price": "price"}, date(2025, 1, 1), date(2025, 1, 31))
