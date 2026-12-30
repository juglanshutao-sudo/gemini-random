import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit

class TestAuditor(unittest.TestCase):
    def test_detects_vulnerable_config_and_emits_sarif(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  vikunja:\n    image: vikunja/vikunja:2.6.0\n    environment:\n      VIKUNJA_SERVICE_JWTSECRET: shortsecret\n      VIKUNJA_CORS_ORIGINS: 'http://localhost:3456'\n      VIKUNJA_SERVICE_ENABLEREGISTRATION: 'true'\n      VIKUNJA_SERVICE_PUBLICURL: 'http://tasks.example.org'\n")
            res = audit(compose_path=cpath)
            ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("VIKU-001", ids)
            self.assertEqual(res["sarif"]["version"], "2.1.0")
            self.assertGreaterEqual(len(res["findings"]), 3)

    def test_clean_hardened_config_passes(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  vikunja:\n    image: vikunja/vikunja:2.7.0\n    environment:\n      VIKUNJA_SERVICE_JWTSECRET: 'Z8y7X6w5V4u3T2s1R0q9P8o7N6m5L4k3J2i1'\n      VIKUNJA_CORS_ORIGINS: 'https://tasks.example.org'\n      VIKUNJA_SERVICE_ENABLEREGISTRATION: 'false'\n      VIKUNJA_SERVICE_PUBLICURL: 'https://tasks.example.org'\n")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
