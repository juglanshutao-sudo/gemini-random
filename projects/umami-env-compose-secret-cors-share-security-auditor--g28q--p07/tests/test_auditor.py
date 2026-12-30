import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestUmamiAuditor(unittest.TestCase):
    def test_postgresql_prefixed_vulnerable_tag_and_ssl_downgrade(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  umami:
    image: ghcr.io/umami-software/umami:postgresql-v3.5.0
    ports: ["3000:3000"]
    environment:
      APP_SECRET: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      DATABASE_URL: "postgresql://u:pw@db:5432/umami?sslmode=prefer"
      ALLOWED_ORIGINS: "https://*"
      DISABLE_LOGIN: "true"
""")
            res = audit(compose_path=cpath)
            ids = {x["rule_id"] for x in res["findings"]}
            for rid in ("UMAMI-001", "UMAMI-002", "UMAMI-003", "UMAMI-004", "UMAMI-005", "UMAMI-006"):
                self.assertIn(rid, ids)

    def test_hardened_3_5_1(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  umami:
    image: ghcr.io/umami-software/umami:postgresql-v3.5.1
    ports: ["127.0.0.1:3000:3000"]
    environment:
      APP_SECRET: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
      DATABASE_URL: "postgresql://analytics:S9#kL2pQ8@db:5432/umami?sslmode=require"
      ALLOWED_ORIGINS: "https://analytics.example.org"
""")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
