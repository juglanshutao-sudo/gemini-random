import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestOpenWebUIAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            c1 = os.path.join(td, "vuln.yml")
            with open(c1, "w") as f:
                f.write("""services:
  webui:
    image: ghcr.io/open-webui/open-webui:main
    ports: ["3000:8080"]
    environment:
      WEBUI_AUTH: "false"
      WEBUI_SECRET_KEY: short
      CORS_ALLOW_ORIGIN: "*"
""")
            ids = {x["rule_id"] for x in audit(compose_path=c1)["findings"]}
            for r in ("OWUI-001", "OWUI-002", "OWUI-003", "OWUI-004", "OWUI-005", "OWUI-006"):
                self.assertIn(r, ids)
            c2 = os.path.join(td, "safe.yml")
            with open(c2, "w") as f:
                f.write("""services:
  webui:
    image: ghcr.io/open-webui/open-webui:v0.6.15
    ports: ["127.0.0.1:3000:8080"]
    environment:
      WEBUI_AUTH: "true"
      WEBUI_SECRET_KEY: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"
      ENABLE_SIGNUP: "false"
      CORS_ALLOW_ORIGIN: "https://chat.example.org"
""")
            self.assertEqual(audit(compose_path=c2)["findings"], [])

if __name__ == "__main__":
    unittest.main()
