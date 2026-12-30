import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit


class TestDokployAuditor(unittest.TestCase):
    def test_vulnerable_cli_flags_weak_db_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            vuln = Path(td) / "vuln.yml"
            vuln.write_text("""services:
  dokploy:
    image: dokploy/dokploy:0.29.7
    command: ["--api.insecure=true"]
    ports:
      - "0.0.0.0:3000:3000"
    volumes:
      - type: bind
        source: /var/run/docker.sock
        target: /var/run/docker.sock
    environment:
      - "BETTER_AUTH_SECRET=changeme"
      - "DATABASE_URL=postgres://dokploy:shortpw@db:5432/dokploy"
""")
            ids = {f[0] for f in audit(compose_path=vuln)}
            self.assertTrue({"DOKP-001", "DOKP-002", "DOKP-003", "DOKP-004", "DOKP-005", "DOKP-ESC5"}.issubset(ids))

            safe = Path(td) / "safe.yml"
            safe.write_text("""services:
  dokploy:
    image: dokploy/dokploy:0.29.8@sha256:abcdef123456
    ports:
      - "127.0.0.1:3000:3000"
    environment:
      BETTER_AUTH_SECRET: "9aF!kL2#pQ8$vR4@mN7^wX1&zB6*cD3%eG5"
      DATABASE_URL: "postgres://dokploy:S9KkL2pQ8!mN4$vR7@db:5432/dokploy?sslmode=require"
      ENABLE_TRAEFIK_DASHBOARD: "false"
""")
            self.assertEqual(audit(compose_path=safe), [])


if __name__ == "__main__":
    unittest.main()
