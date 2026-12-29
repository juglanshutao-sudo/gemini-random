import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cors_audit import audit_cors_policy

class TestCorsAudit(unittest.TestCase):
    def test_detects_critical_cors_bugs(self):
        cfg = {
            "allowed_origins": ["*", "null", "http://prod.example.com"],
            "allow_credentials": True,
            "origin_regex": "https://app.example.com",
            "allowed_methods": ["*"],
            "max_age": 100000,
        }
        ids = {f["id"] for f in audit_cors_policy(cfg)}
        self.assertTrue({"CORS001", "CORS002", "CORS003", "CORS005", "CORS006", "CORS008", "CORS010"}.issubset(ids))

    def test_safe_cors_clean(self):
        cfg = {
            "allowed_origins": ["https://app.example.com"],
            "allow_credentials": True,
            "origin_regex": r"^https://[a-z0-9-]+\.example\.com$",
            "allowed_methods": ["GET", "POST"],
            "allowed_headers": ["Content-Type", "Authorization"],
            "max_age": 3600,
        }
        self.assertEqual(audit_cors_policy(cfg), [])

if __name__ == "__main__":
    unittest.main()
