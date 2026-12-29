import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cors_audit import audit_cors_policy

class TestCorsAudit(unittest.TestCase):
    def test_alternation_bypass_localhost_spoof_and_charclass_dot(self):
        cfg = {
            "allowed_origins": ["http://localhost.evil.com"],
            "allow_credentials": True,
            "origin_regex": "^a|b$",
        }
        ids = {f["id"] for f in audit_cors_policy(cfg)}
        self.assertIn("CORS003", ids)
        self.assertIn("CORS005", ids)
        # Dot inside [...] must NOT trigger CORS006
        safe = {"allowed_origins": ["https://a.com"], "origin_regex": r"^https://[a-z0-9.-]+\.example\.com$"}
        self.assertEqual(audit_cors_policy(safe), [])
        # Non-dict / None crash guard
        self.assertEqual(audit_cors_policy([])[0]["id"], "CORS000")
        self.assertEqual(audit_cors_policy({"allowed_origins": [None]})[0]["id"], "CORS000")

if __name__ == "__main__":
    unittest.main()
