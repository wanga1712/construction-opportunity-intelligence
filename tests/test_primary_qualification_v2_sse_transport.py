import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.services.primary_qualification_v2.gonka_client import MODEL, call_deepseek
from src.services.primary_qualification_v2 import runtime
from src.services.primary_qualification_v2.sse_client import StreamState, consume_sse


class SseTransportTests(unittest.TestCase):
    def test_runtime_persists_valid_result_and_is_idempotent(self):
        today = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).date().isoformat()
        source = {
            "contract_version": "primary_qualification.v2",
            "procurement": {"source_id": 9, "source_table": "reestr_contract_44_fz", "assessed_at": today, "title": "Ремонт здания"},
            "comparative_price": {"historical": {"as_of_date": today}, "current": {"as_of_date": today}},
        }
        answer = {
            "contract_version": "primary_qualification.v2", "normalized_title": "Ремонт здания",
            "source_contour": "PUBLIC_44FZ", "procurement_character": "OBJECT_PROJECT",
            "work_type": "REPAIR", "object_classification": {"sector": "SOCIAL", "type": "Здание", "subtype": "Школа"},
            "preliminary_medal": "SILVER",
            "rationale": {"source_contour": "Из реестра", "procurement_character": "Ремонт объекта", "object_classification": "Социальное здание", "preliminary_medal": "Достаточно данных"},
            "insufficient_data": False, "missing_data": [],
        }
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            runtime, "call_deepseek", return_value={"http_status": 200, "done": True, "content": json.dumps(answer), "usage": {"total_tokens": 5}}
        ) as call:
            first = runtime.qualify_primary_v2(source, endpoint="https://example.invalid", api_key="x", result_directory=tmp)
            second = runtime.qualify_primary_v2(source, endpoint="https://example.invalid", api_key="x", result_directory=tmp)
        self.assertEqual(first["status"], "VALIDATED")
        self.assertEqual(first["qualification"]["preliminary_medal"], "SILVER")
        self.assertEqual(second, first)
        call.assert_called_once()

    def test_sse_stream_persists_content_usage_finish_and_done(self):
        raw = io.BytesIO()
        state = StreamState()
        lines = [
            b'data: {"id":"req-1","choices":[{"delta":{"content":"hello"},"finish_reason":null}]}\n', b'\n',
            b'data: {"usage":{"prompt_tokens":12,"completion_tokens":4,"total_tokens":16},"choices":[{"delta":{},"finish_reason":"stop"}]}\n', b'\n',
            b'data: [DONE]\n', b'\n',
        ]
        consume_sse(lines, raw, state)
        self.assertEqual(state.content, "hello")
        self.assertEqual(state.finish_reasons, ["stop"])
        self.assertEqual(state.usage["total_tokens"], 16)
        self.assertTrue(state.done)
        self.assertEqual(raw.getvalue(), b"".join(lines))

    def test_request_uses_verified_parameters_and_persists_raw_stream(self):
        class FakeResponse:
            status = 200
            headers = {"x-request-id": "req-canary"}
            lines = [
                b'data: {"choices":[{"delta":{"content":"ok"},"finish_reason":"stop"}]}\n', b'\n',
                b'data: [DONE]\n', b'\n',
            ]
            def __iter__(self):
                return iter(self.lines)
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "response.sse"
            with patch("src.services.primary_qualification_v2.gonka_client.urllib.request.urlopen", return_value=FakeResponse()) as urlopen:
                result = call_deepseek("https://example.invalid/v1/chat/completions", "test-key", "prompt", "input", target)
            payload = json.loads(urlopen.call_args.args[0].data)
            self.assertEqual(payload["model"], MODEL)
            self.assertTrue(payload["stream"])
            self.assertEqual(payload["reasoning_effort"], "none")
            self.assertEqual(payload["temperature"], 0.1)
            self.assertEqual(result["http_status"], 200)
            self.assertTrue(result["done"])
            self.assertEqual(result["content"], "ok")
            self.assertEqual(result["provider_request_id"], "req-canary")
            self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
