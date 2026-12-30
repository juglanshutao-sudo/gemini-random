import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestPenpotAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            c1 = os.path.join(td, "vuln.yml")
            with open(c1, "w") as f:
                f.write("""services:
  penpot-backend:
    image: penpotapp/backend:2.10.1
    ports: ["9001:9001"]
    environment:
      PENPOT_SECRET_KEY: changeme-secret
      PENPOT_FLAGS: "enable-registration disable-secure-session-cookies"
      PENPOT_PUBLIC_URI: "http://design.local"
""")
            ids = {x["rule_id"] for x in audit(compose_path=c1)["findings"]}
            for r in ("PENPOT-001", "PENPOT-002", "PENPOT-003", "PENPOT-004", "PENPOT-005", "PENPOT-006"):
                self.assertIn(r, ids)
            c2 = os.path.join(td, "safe.yml")
            with open(c2, "w") as f:
                f.write("""services:
  penpot-backend:
    image: penpotapp/backend:2.11.0
    ports: ["127.0.0.1:9001:9001"]
    environment:
      PENPOT_SECRET_KEY: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
      PENPOT_FLAGS: "disable-registration enable-smtp"
      PENPOT_PUBLIC_URI: "https://design.example.org"
""")
            self.assertEqual(audit(compose_path=c2)["findings"], [])

if __name__ == "__main__":
    unittest.main()
