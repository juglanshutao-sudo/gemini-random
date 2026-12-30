import tempfile
import unittest
from pathlib import Path
from src.auditor import RULE_CATALOG, audit_file, run_cli, to_sarif


class TestRedashAuditorV2(unittest.TestCase):
    def test_detects_weak_env_and_sarif_catalog(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(
                "REDASH_COOKIE_SECRET=change-me-in-prod\n"
                "REDASH_ENFORCE_PRIVATE_IP_BLOCK=\"false\" # comment\n"
                "REDASH_HOST=http://bi.example.com\n"
                "REDASH_ENFORCE_HTTPS=${HTTPS:-false}\n"
            )
            ids = {f.rule_id for f in audit_file(p)}
            self.assertTrue({"REDASH-001", "REDASH-002", "REDASH-003", "REDASH-004", "REDASH-005"}.issubset(ids))
            sarif = to_sarif("redash-security-auditor", audit_file(p), RULE_CATALOG)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(len(sarif["runs"][0]["tool"]["driver"]["rules"]), len(RULE_CATALOG))

    def test_compose_multi_service_scoping_and_ports(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "docker-compose.yml"
            p.write_text(
                "services:\n"
                "  server:\n"
                "    image: redash/redash\n"
                "    ports:\n"
                "      - '5000:5000'\n"
                "    environment:\n"
                "      - REDASH_COOKIE_SECRET=short\n"
                "      - REDASH_SECRET_KEY=Xy9!kLm2@pQr5#sTv8$wYz1%bCd4^eFg7\n"
                "  worker:\n"
                "    # image: redash/redash:latest\n"
                "    environment:\n"
                "      REDASH_COOKIE_SECRET: Xy9!kLm2@pQr5#sTv8$wYz1%bCd4^eFg7\n"
                "      REDASH_SECRET_KEY: Xy9!kLm2@pQr5#sTv8$wYz1%bCd4^eFg7\n"
            )
            ids = {f.rule_id for f in audit_file(p)}
            # Worker's strong secret must NOT overwrite server's weak secret!
            self.assertIn("REDASH-001", ids)
            self.assertIn("REDASH-009", ids)
            self.assertIn("REDASH-010", ids)

    def test_cli_nonexistent_path_returns_error(self):
        rc = run_cli("redash-security-auditor", audit_file, RULE_CATALOG, ["/nonexistent/path/.env"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
