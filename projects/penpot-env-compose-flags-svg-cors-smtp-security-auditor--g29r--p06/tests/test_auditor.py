import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit, main


class TestPenpotAuditor(unittest.TestCase):
    def test_vulnerable_comma_flags_smtp_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            vuln = Path(td) / "vuln.yml"
            vuln.write_text("""services:
  penpot-backend:
    image: penpotapp/backend:2.12.0
    ports:
      - "0.0.0.0:9001:9001"
    environment:
      - "PENPOT_SECRET_KEY=default"
      - "PENPOT_FLAGS=disable-registration,enable-registration,disable-secure-session-cookies"
      - "PENPOT_PUBLIC_URI=http://design.example.com"
      - "PENPOT_SMTP_ENABLED=true"
      - "PENPOT_SMTP_TLS=false"
      - "PENPOT_SMTP_SSL=false"
""")
            ids = {f[0] for f in audit(compose_path=vuln)}
            self.assertTrue({"PENPOT-001", "PENPOT-002", "PENPOT-003", "PENPOT-004", "PENPOT-005", "PENPOT-006", "PENPOT-007"}.issubset(ids))
            self.assertEqual(main(["--compose", str(vuln), "--fail-on", "critical"]), 2)

            safe = Path(td) / "safe.yml"
            safe.write_text("""services:
  proxy:
    image: caddy:2.8
    ports:
      - "80:80"
  penpot-backend:
    image: penpotapp/backend:2.14.0@sha256:123456abcdef
    ports:
      - "127.0.0.1:9001:9001"
    environment:
      PENPOT_SECRET_KEY: "9aF!kL2#pQ8$vR4@mN7^wX1&zB6*cD3%eG5"
      PENPOT_FLAGS: "disable-registration enable-login-with-password"
      PENPOT_PUBLIC_URI: "https://design.example.com"
      PENPOT_SMTP_ENABLED: "true"
      PENPOT_SMTP_TLS: "true"
      PENPOT_SMTP_PASSWORD: "Zx9!Qp2#Lm7$Wv4@Kn8"
""")
            self.assertEqual(audit(compose_path=safe), [])


if __name__ == "__main__":
    unittest.main()
