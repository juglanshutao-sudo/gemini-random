import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit, to_sarif, main


class TestOpenWebUIAuditor(unittest.TestCase):
    def test_vulnerable_quoted_list_long_syntax_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            vuln = Path(td) / "vuln.yml"
            vuln.write_text("""services:
  open-webui:
    image: ghcr.io/open-webui/open-webui:v0.6.5
    privileged: true
    ports:
      - target: 8080
        published: 3000
        host_ip: 0.0.0.0
    environment:
      - "WEBUI_AUTH=false"
      - "WEBUI_SECRET_KEY=changeme"
      - "ENABLE_SIGNUP=true"
      - "CORS_ALLOW_ORIGIN=*,https://chat.example.org"
""")
            ids = {f[0] for f in audit(compose_path=vuln)}
            self.assertTrue({"OWUI-001", "OWUI-002", "OWUI-003", "OWUI-004", "OWUI-005", "OWUI-006", "OWUI-ESC1"}.issubset(ids))
            sarif = to_sarif("open-webui-security-auditor", audit(compose_path=vuln), "vuln.yml")
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertIn("locations", sarif["runs"][0]["results"][0])
            self.assertEqual(main(["--compose", str(vuln), "--fail-on", "critical"]), 2)

            safe = Path(td) / "safe.yml"
            safe.write_text("""services:
  proxy:
    image: nginx:1.27
    ports:
      - "80:80"
  open-webui:
    image: ghcr.io/open-webui/open-webui:v0.8.15@sha256:abcdef123456
    ports:
      - "127.0.0.1:3000:8080"
    environment:
      WEBUI_AUTH: "true"
      WEBUI_SECRET_KEY: "9aF!kL2#pQ8$vR4@mN7^wX1&zB6*cD3%eG5"
      ENABLE_SIGNUP: "false"
      CORS_ALLOW_ORIGIN: "https://chat.example.org"
""")
            self.assertEqual(audit(compose_path=safe), [])
            self.assertEqual(main(["--compose", str(safe), "--fail-on", "high"]), 0)


if __name__ == "__main__":
    unittest.main()
