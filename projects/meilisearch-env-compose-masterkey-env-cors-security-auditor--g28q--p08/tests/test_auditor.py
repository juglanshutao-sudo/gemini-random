import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestMeilisearchAuditor(unittest.TestCase):
    def test_vulnerable_and_cors_debug(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  meili:
    image: getmeili/meilisearch:v1.56.0
    ports: ["7700:7700"]
    environment:
      MEILI_ENV: development
      MEILI_MASTER_KEY: short
      MEILI_HTTP_ALLOWED_ORIGINS: "*"
      MEILI_LOG_LEVEL: DEBUG
""")
            res = audit(compose_path=cpath)
            ids = {x["rule_id"] for x in res["findings"]}
            for rid in ("MEILI-001", "MEILI-002", "MEILI-003", "MEILI-004", "MEILI-005", "MEILI-006", "MEILI-007"):
                self.assertIn(rid, ids)

    def test_command_flags_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  meili:
    image: getmeili/meilisearch:v1.56.1
    command: ["meilisearch", "--env=production", "--no-analytics"]
    ports: ["127.0.0.1:7700:7700"]
    environment:
      MEILI_MASTER_KEY: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
""")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
