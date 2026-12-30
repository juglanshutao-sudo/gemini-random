import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestDokployAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            c1 = os.path.join(td, "vuln.yml")
            with open(c1, "w") as f:
                f.write("""services:
  dokploy:
    image: dokploy/dokploy:v0.29.7
    ports: ["3000:3000"]
    volumes: ["/var/run/docker.sock:/var/run/docker.sock"]
    environment:
      BETTER_AUTH_SECRET: weak
      DATABASE_URL: "postgresql://dokploy:dokploy@db:5432/dokploy?sslmode=disable"
      ENABLE_TRAEFIK_DASHBOARD: "true"
""")
            ids = {x["rule_id"] for x in audit(compose_path=c1)["findings"]}
            for r in ("DOKP-001", "DOKP-002", "DOKP-003", "DOKP-004", "DOKP-005", "DOKP-ESC5"):
                self.assertIn(r, ids)
            c2 = os.path.join(td, "safe.yml")
            with open(c2, "w") as f:
                f.write("""services:
  dokploy:
    image: dokploy/dokploy:v0.29.8
    ports: ["127.0.0.1:3000:3000"]
    environment:
      BETTER_AUTH_SECRET: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
      DATABASE_URL: "postgresql://dpuser:S9#kL2pQ8@db:5432/dokploy?sslmode=require"
""")
            self.assertEqual(audit(compose_path=c2)["findings"], [])

if __name__ == "__main__":
    unittest.main()
