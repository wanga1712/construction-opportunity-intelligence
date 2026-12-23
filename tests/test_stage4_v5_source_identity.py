import hashlib
import unittest
from unittest.mock import Mock

from tender_documents_research.document_processor.documentation_links_loader import (
    SourceLinksRepository, SourceProcurementIdentity, SourceLinkIdentityError,
)


class Stage4V5SourceIdentityTests(unittest.TestCase):
    URL = "https://fixture.example/doc?a=1&b=2"
    TABLE = "links_documentation_44_fz"

    def resolve(self, rows, v5=True, family="44"):
        db = Mock()
        db.execute_query.return_value = rows
        repo = SourceLinksRepository(db, "tender_monitor", physical_identity_v5=v5)
        return repo.resolve_links(SourceProcurementIdentity(
            f"reestr_contract_{family}_fz", 1, "C-1", family))

    def test_distinct_source_ids_same_url_and_name_remain_distinct(self):
        rows = [(101,self.URL,"same.zip"), (102,self.URL,"same.zip")]
        resolved = self.resolve(rows)
        self.assertEqual([row[2] for row in resolved], [101,102])
        self.assertEqual(len({row[3] for row in resolved}), 2)
        self.assertEqual(len(self.resolve(rows, v5=False)), 1)

    def test_stable_normalized_url_and_exact_duplicate(self):
        equivalent = "https://FIXTURE.example/doc?b=2&a=1"
        rows = [(101,self.URL,"same.zip"),(101,equivalent,"same.zip")]
        self.assertEqual(len(self.resolve(rows)),1)
        self.assertEqual(self.resolve(rows)[0][3],
                         self.resolve([(101,equivalent,"same.zip")])[0][3])

    def test_multiple_distinct_locators_on_same_source_row(self):
        rows = [(101,[self.URL,"https://fixture.example/other"],"same.zip")]
        resolved = self.resolve(rows)
        self.assertEqual(len(resolved),2)
        self.assertEqual(len({row[3] for row in resolved}),2)

    def test_source_family_is_part_of_identity(self):
        rows = [(101,self.URL,"same.zip")]
        self.assertNotEqual(self.resolve(rows, family="44")[0][3],
                            self.resolve(rows, family="223")[0][3])

    def test_legacy_key_is_not_changed(self):
        expected = hashlib.sha256(self.URL.encode()).hexdigest()
        self.assertEqual(self.resolve([(101,self.URL,"same.zip")],v5=False)[0][3],expected)

    def test_missing_native_id_or_conflicting_metadata_fails(self):
        with self.assertRaises(SourceLinkIdentityError):
            self.resolve([(None,self.URL,"same.zip")])
        with self.assertRaises(SourceLinkIdentityError):
            self.resolve([(101,self.URL,"one.zip"),(101,self.URL,"two.zip")])


if __name__ == "__main__":
    unittest.main()
