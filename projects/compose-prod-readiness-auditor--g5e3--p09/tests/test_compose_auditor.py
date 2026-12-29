import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from compose_auditor import audit_compose


class TestComposeAuditor(unittest.TestCase):
    def test_detects_real_world_compose_hazards(self):
        yml = """
version: "3.9"
services:
  db:
    image: mysql:latest
    privileged: true
    ports:
      - "3306:3306"
    volumes:
      - .:/var/lib/mysql
    environment:
      MYSQL_ALLOW_EMPTY_PASSWORD: "yes"
    healthcheck:
      test: ["mysqladmin", "ping"]
"""
        ids = {f.rule_id for f in audit_compose(yml)}
        for expected in ("CMP001", "CMP002", "CMP004", "CMP005", "CMP006", "CMP007", "CMP009", "CMP010"):
            self.assertIn(expected, ids)

    def test_hardened_service_passes(self):
        yml = """
services:
  api:
    image: ghcr.io/acme/api:1.4.2
    ports:
      - "127.0.0.1:8080:8080"
    environment:
      DB_PASSWORD: "${DB_PASSWORD}"
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:8080/health || exit 1"]
"""
        self.assertEqual(audit_compose(yml), [])


if __name__ == "__main__":
    unittest.main()
