import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestForgejoAuditor(unittest.TestCase):
    def test_vulnerable_multi_webhook_and_ini_booleans(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  forgejo:
    image: codeberg.org/forgejo/forgejo:17.0.4
    ports: ["3000:3000", "22:22"]
    environment:
      FORGEJO__actions__ENABLED: "yes"
      FORGEJO__service__DISABLE_REGISTRATION: "no"
      FORGEJO__webhook__ALLOWED_HOST_LIST: "example.com, 169.254.169.254, private"
      FORGEJO__security__COOKIE_SECURE: "off"
      FORGEJO__security__INSTALL_LOCK: "false"
""")
            res = audit(compose_path=cpath)
            ids = {x["rule_id"] for x in res["findings"]}
            for rid in ("FORGE-001", "FORGE-002", "FORGE-003", "FORGE-004", "FORGE-005", "FORGE-006", "FORGE-007", "FORGE-008"):
                self.assertIn(rid, ids)

    def test_hardened_17_0_5(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  forgejo:
    image: codeberg.org/forgejo/forgejo:17.0.5
    ports: ["127.0.0.1:3000:3000"]
    environment:
      FORGEJO__actions__ENABLED: "true"
      FORGEJO__service__DISABLE_REGISTRATION: "yes"
      FORGEJO__security__SECRET_KEY: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
      FORGEJO__security__INTERNAL_TOKEN: "a8@M3nP6$qR9wT2!yV5xZ7#cB4fG1hJ0"
      FORGEJO__webhook__ALLOWED_HOST_LIST: "hooks.example.org"
      FORGEJO__security__COOKIE_SECURE: "true"
      FORGEJO__security__INSTALL_LOCK: "true"
""")
            res = audit(compose_path=cpath)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
