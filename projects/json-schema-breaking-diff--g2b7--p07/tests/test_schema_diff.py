import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import schema_diff as sd

class TestSchemaDiff(unittest.TestCase):
    def test_request_vs_response_and_ref_siblings(self):
        old = {
            "$defs": {"Status": {"type": "string", "enum": ["open", "closed"]}},
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {"type": "string"},
                "status": {"$ref": "#/$defs/Status"},
            },
        }
        new = {
            "$defs": {"Status": {"type": "string", "enum": ["open", "closed", "pending"]}},
            "type": "object",
            "required": ["id", "tenant"],
            "properties": {
                "id": {"type": "string"},
                "tenant": {"type": "string"},
                "status": {"$ref": "#/$defs/Status", "x-sunset": "2027-01-01"},
            },
        }
        rep_req = sd.diff_schemas(old, new, mode="request")
        self.assertEqual(rep_req["semver_verdict"], "MAJOR")
        self.assertTrue(any(c["kind"] == "x-sunset_updated" for c in rep_req["changes"]))

        rep_resp = sd.diff_schemas(old, new, mode="response", strict_enum=True)
        self.assertEqual(rep_resp["semver_verdict"], "MAJOR")
        self.assertTrue(any(c["kind"] == "enum_value_added" and c["severity"] == "BREAKING" for c in rep_resp["changes"]))

if __name__ == "__main__":
    unittest.main()

class TestSchemaDiffV2(unittest.TestCase):
    def test_circular_allof_no_recursion_error(self):
        cyc = {"$defs": {"A": {"allOf": [{"$ref": "#/$defs/A"}]}}, "$ref": "#/$defs/A"}
        rep = sd.diff_schemas(cyc, cyc)
        self.assertEqual(rep["semver_verdict"], "PATCH")
