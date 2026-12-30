import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor

class TestDifyAuditor(unittest.TestCase):
    def test_vulnerable_and_redteam(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("SECRET_KEY=short\nCODE_EXECUTION_API_KEY=weak123\nDEBUG=true # prod debug\nCONSOLE_CORS_ALLOW_ORIGINS=https://a.example, *\n")
            open(compp, "w").write("""services:
  api:
    image: langgenius/dify-api:1.13.0
    privileged: true
  sandbox:
    image: langgenius/dify-sandbox:0.2.10
""")
            res = auditor.audit(envp, compp)
            ids = {f["rule_id"] for f in res["findings"]}
            for req in ("DIFY-001", "DIFY-002", "DIFY-003", "DIFY-004", "DIFY-005", "DIFY-006", "DIFY-ESC1"):
                self.assertIn(req, ids)

    def test_sandbox_image_not_false_positive(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("SECRET_KEY=K9x!pQ7#mR2$vL5^wN8&zB4*cF1@hJ6t\nCODE_EXECUTION_API_KEY=A7#mK2$pQ9!vR4^xL8\nSSRF_PROXY_HTTP_URL=http://ssrf_proxy:3128\nWEB_API_CORS_ALLOW_ORIGINS=https://app.example.com\n")
            open(compp, "w").write("""services:
  api:
    image: langgenius/dify-api:1.13.1
  sandbox:
    image: langgenius/dify-sandbox:0.2.10
""")
            res = auditor.audit(envp, compp)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
