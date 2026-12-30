import unittest, sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_ghost_config, to_sarif, RULES

class TestGhostV2(unittest.TestCase):
    def test_url_bypass_tls_reject_and_real_line_numbers(self):
        cfg = json.dumps({
            "url": "http://blog.example.com/localhost",
            "server": {"host": "0.0.0.0", "port": 2368},
            "spam": False,
            "mail": {"options": {"secure": False, "tls": {"rejectUnauthorized": False}}},
        }, indent=2)
        f = audit_ghost_config(cfg)
        ids = {x["rule_id"] for x in f}
        self.assertIn("GH-TLS-001", ids)
        self.assertIn("GH-NET-001", ids)
        self.assertIn("GH-AUTH-001", ids)
        self.assertIn("GH-MAIL-001", ids)
        self.assertTrue(any(x["line"] > 1 for x in f))

    def test_starttls_587_not_false_positive_and_malformed_safe(self):
        good = json.dumps({
            "url": "https://blog.example.com",
            "server": {"host": "127.0.0.1", "port": 2368},
            "mail": {"options": {"port": 587, "secure": False, "requireTLS": True}},
        })
        self.assertEqual(audit_ghost_config(good), [])
        bad_json = audit_ghost_config("{broken")
        self.assertEqual(bad_json[0]["rule_id"], "GH-PARSE-001")

if __name__ == "__main__":
    unittest.main()
