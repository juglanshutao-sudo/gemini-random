import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit


class TestMealieAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            vuln = Path(td) / "vuln.yml"
            vuln.write_text("""services:
  mealie:
    image: ghcr.io/mealie-recipes/mealie:v3.8.0
    ports:
      - "0.0.0.0:9925:9000"
    environment:
      - "ALLOW_SIGNUP=true"
      - "BASE_URL=http://recipes.example.com"
      - "DB_ENGINE=postgres"
      - "LOG_LEVEL=DEBUG"
      - "SMTP_HOST=smtp.example.com"
      - "SMTP_AUTH_STRATEGY=NONE"
""")
            ids = {f[0] for f in audit(compose_path=vuln)}
            self.assertTrue({"MEALIE-001", "MEALIE-002", "MEALIE-003", "MEALIE-004", "MEALIE-005", "MEALIE-006", "MEALIE-007"}.issubset(ids))

            safe = Path(td) / "safe.yml"
            safe.write_text("""services:
  mealie:
    image: ghcr.io/mealie-recipes/mealie:v3.9.2@sha256:abcdef123456
    ports:
      - "127.0.0.1:9925:9000"
    environment:
      ALLOW_SIGNUP: "false"
      BASE_URL: "https://recipes.example.com"
      POSTGRES_PASSWORD: "9aF!kL2#pQ8$vR4@mN7^wX1&"
      LOG_LEVEL: "INFO"
      SMTP_HOST: "smtp.example.com"
      SMTP_AUTH_STRATEGY: "TLS"
""")
            self.assertEqual(audit(compose_path=safe), [])


if __name__ == "__main__":
    unittest.main()
