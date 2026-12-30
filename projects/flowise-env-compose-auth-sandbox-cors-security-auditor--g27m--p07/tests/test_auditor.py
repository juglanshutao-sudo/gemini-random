import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit

class TestAuditor(unittest.TestCase):
    def test_detects_vulnerable_config_and_emits_sarif(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  flowise:\n    image: flowiseai/flowise:3.1.4\n    environment:\n      FLOWISE_USERNAME: admin\n      FLOWISE_PASSWORD: password123\n      TOOL_FUNCTION_EXTERNAL_DEP: 'puppeteer,axios'\n      CORS_ORIGINS: '*'\n")
            res = audit(compose_path=cpath)
            ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("FLOW-001", ids)
            self.assertEqual(res["sarif"]["version"], "2.1.0")
            self.assertGreaterEqual(len(res["findings"]), 3)

    def test_clean_hardened_config_passes(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  flowise:\n    image: flowiseai/flowise:3.1.5\n    environment:\n      FLOWISE_USERNAME: ops_owner\n      FLOWISE_PASSWORD: 'V7#kL9$mQ2@pX5!rN8^'\n      FLOWISE_SECRETKEY_OVERWRITE: 'a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8'\n      TOOL_FUNCTION_EXTERNAL_DEP: 'lodash'\n      CORS_ORIGINS: 'https://flowise.example.org'\n")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
