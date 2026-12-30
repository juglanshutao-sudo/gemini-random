import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestMealieAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            c1 = os.path.join(td, "vuln.yml")
            with open(c1, "w") as f:
                f.write("""services:
  mealie:
    image: ghcr.io/mealie-recipes/mealie:v2.8.0
    ports: ["9925:9000"]
    environment:
      ALLOW_SIGNUP: "true"
      BASE_URL: "http://recipes.local"
      POSTGRES_PASSWORD: "mealie"
""")
            ids = {x["rule_id"] for x in audit(compose_path=c1)["findings"]}
            for r in ("MEALIE-001", "MEALIE-002", "MEALIE-003", "MEALIE-004", "MEALIE-006"):
                self.assertIn(r, ids)
            c2 = os.path.join(td, "safe.yml")
            with open(c2, "w") as f:
                f.write("""services:
  mealie:
    image: ghcr.io/mealie-recipes/mealie:v3.0.2
    ports: ["127.0.0.1:9925:9000"]
    environment:
      ALLOW_SIGNUP: "false"
      BASE_URL: "https://recipes.example.org"
      POSTGRES_PASSWORD: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
""")
            self.assertEqual(audit(compose_path=c2)["findings"], [])

if __name__ == "__main__":
    unittest.main()
