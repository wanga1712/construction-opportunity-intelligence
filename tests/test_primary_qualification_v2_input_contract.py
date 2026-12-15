import unittest
from src.services.primary_qualification_v2.runtime import build_primary_input_from_wip713


def row(**extra):
    value = dict(
        initial_price=100, start_date="2026-12-01", end_date="2026-12-31",
        cohort_source_table="reestr_contract_44_fz", cohort_source_id=7,
        contract_number="X", title="Title", okpd_code="01", okpd_name="Name",
        historical=dict(sample_size=0, median_price=None, price_percentile=None),
        current=dict(sample_size=0, median_price=None, price_percentile=None),
    )
    value.update(extra)
    return value


class PrimaryInputOptionalFieldTests(unittest.TestCase):
    def test_preserves_available_official_fields_and_multiple_okpd(self):
        source = build_primary_input_from_wip713(row(
            official_description="Verified description",
            publication_at="2026-11-30T12:00:00Z", customer_inn="1234567890",
            okpd_codes=["01", "02"], okpd_names=["Name", "Second"],
            okpd_hierarchy=["01", "01.2"],
        ), {})
        procurement = source["procurement"]
        self.assertEqual(procurement["official_description"], "Verified description")
        self.assertEqual(procurement["publication_at"], "2026-11-30T12:00:00Z")
        self.assertEqual(procurement["customer_inn"], "1234567890")
        self.assertEqual(procurement["okpd_codes"], ["01", "02"])
        self.assertEqual(procurement["okpd_names"], ["Name", "Second"])
        self.assertEqual(procurement["okpd_hierarchy"], ["01", "01.2"])

    def test_absent_optional_fields_remain_unknown(self):
        procurement = build_primary_input_from_wip713(row(), {})["procurement"]
        self.assertIsNone(procurement["official_description"])
        self.assertIsNone(procurement["publication_at"])
        self.assertIsNone(procurement["customer_inn"])
        self.assertEqual(procurement["okpd_codes"], ["01"])
        self.assertEqual(procurement["okpd_names"], ["Name"])
        self.assertEqual(procurement["okpd_hierarchy"], [])


if __name__ == "__main__":
    unittest.main()

