import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestWallabagAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            c1 = os.path.join(td, "vuln.yml")
            with open(c1, "w") as f:
                f.write("""services:
  wallabag:
    image: wallabag/wallabag:2.6.17
    ports: ["8080:80"]
    environment:
      SYMFONY__ENV__SECRET: ThisTokenIsNotSoSecretChangeIt
      SYMFONY__ENV__FOSUSER_REGISTRATION: "true"
      SYMFONY__ENV__DOMAIN_NAME: "http://read.local"
""")
            ids = {x["rule_id"] for x in audit(compose_path=c1)["findings"]}
            for r in ("WBAG-001", "WBAG-002", "WBAG-003", "WBAG-004", "WBAG-006"):
                self.assertIn(r, ids)
            c2 = os.path.join(td, "safe.yml")
            with open(c2, "w") as f:
                f.write("""services:
  wallabag:
    image: wallabag/wallabag:2.6.18
    ports: ["127.0.0.1:8080:80"]
    environment:
      SYMFONY__ENV__SECRET: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
      SYMFONY__ENV__FOSUSER_REGISTRATION: "false"
      SYMFONY__ENV__DOMAIN_NAME: "https://read.example.org"
""")
            self.assertEqual(audit(compose_path=c2)["findings"], [])

if __name__ == "__main__":
    unittest.main()
