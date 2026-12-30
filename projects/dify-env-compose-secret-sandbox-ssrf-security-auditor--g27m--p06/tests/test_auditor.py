import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit

class TestAuditor(unittest.TestCase):
    def test_detects_vulnerable_config_and_emits_sarif(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  api:\n    image: langgenius/dify-api:1.12.0\n    environment:\n      SECRET_KEY: sk-test-secret\n      CODE_EXECUTION_API_KEY: dify-sandbox\n      WEB_API_CORS_ALLOW_ORIGINS: '*'\n      DEBUG: 'true'\n")
            res = audit(compose_path=cpath)
            ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("DIFY-001", ids)
            self.assertEqual(res["sarif"]["version"], "2.1.0")
            self.assertGreaterEqual(len(res["findings"]), 3)

    def test_clean_hardened_config_passes(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            open(cpath, "w").write("services:\n  api:\n    image: langgenius/dify-api:1.13.1\n    environment:\n      SECRET_KEY: '9f8e7d6c5b4a39281706f5e4d3c2b1a09f8e7d6c5b4a'\n      CODE_EXECUTION_API_KEY: 'xK9#mP2$vL8@nQ4!wR7^zT1&bN6*cM3'\n      SSRF_PROXY_HTTP_URL: 'http://ssrf_proxy:3128'\n      WEB_API_CORS_ALLOW_ORIGINS: 'https://dify.example.org'\n      DEBUG: 'false'\n")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
