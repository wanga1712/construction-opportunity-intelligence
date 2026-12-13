import unittest

from src.services.primary_qualification_v2.json_content import parse_json_content
from src.services.primary_qualification_v2.qualification_v2 import ContractError, validate_primary_qualification_v2


VALID = {
    "contract_version": "primary_qualification.v2",
    "normalized_title": "Ремонт здания",
    "source_contour": "PUBLIC_44FZ",
    "procurement_character": "OBJECT_PROJECT",
    "work_type": "REPAIR",
    "object_classification": {"sector": "SOCIAL", "type": "Школа", "subtype": "Средняя школа"},
    "preliminary_medal": "SILVER",
    "rationale": {"source_contour": "44-ФЗ", "procurement_character": "Ремонт", "object_classification": "Школа", "preliminary_medal": "Есть перспективность"},
    "insufficient_data": False,
    "missing_data": [],
}


class StrictJsonContentTests(unittest.TestCase):
    def test_plain_json(self):
        value, operation = parse_json_content('{"x":1}')
        self.assertEqual(value, {"x": 1})
        self.assertEqual(operation, "NONE")

    def test_json_markdown_fences(self):
        for fence in ("```json\n{\"x\":1}\n```", "```\n{\"x\":1}\n```"):
            with self.subTest(fence=fence):
                value, operation = parse_json_content(fence)
                self.assertEqual(value, {"x": 1})
                self.assertEqual(operation, "STRIPPED_SINGLE_MARKDOWN_JSON_FENCE")

    def test_rejects_unclosed_truncated_multiple_and_outside_text(self):
        samples = (
            "```json\n{\"x\":1}",
            "```json\n{\"x\":\n```",
            '{"x":1}{"y":2}',
            'answer: ```json\n{"x":1}\n```',
            '```json\n{"x":1}\n```\n```json\n{"y":2}\n```',
        )
        for content in samples:
            with self.subTest(content=content), self.assertRaises(ValueError):
                parse_json_content(content)

    def test_rejects_non_contract_object(self):
        parsed, _ = parse_json_content(__import__("json").dumps({**VALID, "extra": "forbidden"}, ensure_ascii=False))
        with self.assertRaises(ContractError):
            validate_primary_qualification_v2(parsed)


if __name__ == "__main__":
    unittest.main()
