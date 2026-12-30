import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestStirlingPdfAuditor(unittest.TestCase):
    def test_latest_fat_and_auth_bypass_and_ssrf(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  spdf:
    image: frooodle/s-pdf:latest-fat
    ports: ["8080:8080"]
    environment:
      DOCKER_ENABLE_SECURITY: "true"
      SECURITY_ENABLELOGIN: "false"
      SECURITY_CSRFDISABLED: "true"
      SYSTEM_ENABLEURLTOPDF: "true"
""")
            res = audit(compose_path=cpath)
            ids = {x["rule_id"] for x in res["findings"]}
            for rid in ("SPDF-001", "SPDF-002", "SPDF-004", "SPDF-005", "SPDF-006"):
                self.assertIn(rid, ids)

    def test_hardened_2_13_2_fat(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  spdf:
    image: frooodle/s-pdf:2.13.2-fat
    ports: ["127.0.0.1:8080:8080"]
    environment:
      DOCKER_ENABLE_SECURITY: "true"
      SECURITY_ENABLELOGIN: "true"
      SYSTEM_ENABLEANALYTICS: "false"
""")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
