from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from apophis_platform.adapters import AdapterError, ingest_from_adapter, parse_payload, read_local, read_http, synthetic_catalog


class AdapterTests(unittest.TestCase):
    def test_all_five_families_pass_synthetic_conformance(self):
        result = ingest_from_adapter(synthetic_catalog())
        self.assertEqual(result["received"], 5)
        self.assertEqual(result["accepted"], 5)
        self.assertFalse(any(item["validation_errors"] for item in result["envelopes"]))

    def test_format_parsers_are_deterministic(self):
        self.assertEqual(parse_payload('{"a":1}', "json"), [{"a": 1}])
        self.assertEqual(parse_payload('{"a":1}\n{"a":2}', "ndjson"), [{"a": 1}, {"a": 2}])
        self.assertEqual(parse_payload('a,b\n1,2\n', "csv"), [{"a": "1", "b": "2"}])

    def test_local_file_adapter_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.json"
            path.write_text('[{"record_id":"x"}]')
            output = read_local(path, "json")
            self.assertEqual(output["records"][0]["record_id"], "x")
            self.assertEqual(output["external_effect"], "none")

    def test_http_adapter_requires_https_and_authorization(self):
        with self.assertRaises(AdapterError):
            read_http("http://example.invalid/data.json", "json", authorized=True)
        with self.assertRaises(AdapterError):
            read_http("https://example.invalid/data.json", "json", authorized=False)


if __name__ == "__main__":
    unittest.main()
