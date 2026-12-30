import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor

class TestVikunjaAuditor(unittest.TestCase):
    def test_vulnerable_and_cors_variants(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("VIKUNJA_CORS_ORIGINS=http://127.0.0.1:3000,null\nVIKUNJA_SERVICE_ENABLEREGISTRATION=true\nVIKUNJA_SERVICE_PUBLICURL=http://tasks.example.com\n")
            open(compp, "w").write("""services:
  vikunja:
    image: vikunja/vikunja:2.6.0
    ports: ["3456:3456"]
""")
            res = auditor.audit(envp, compp)
            ids = {f["rule_id"] for f in res["findings"]}
            for req in ("VIKU-001", "VIKU-002", "VIKU-003", "VIKU-004", "VIKU-005", "VIKU-006"):
                self.assertIn(req, ids)

    def test_jwtsecretfile_honored(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("VIKUNJA_SERVICE_JWTSECRETFILE=/run/secrets/jwt\nVIKUNJA_CORS_ORIGINS=https://tasks.example.com\nVIKUNJA_SERVICE_PUBLICURL=https://tasks.example.com\n")
            open(compp, "w").write("""services:
  vikunja:
    image: vikunja/vikunja:2.7.0
    ports: ["127.0.0.1:3456:3456"]
""")
            res = auditor.audit(envp, compp)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
