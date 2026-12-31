import os, tempfile, unittest
from src.rules import audit_directory


class TestRedmineAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("REDM-002", ids)
        self.assertIn("REDM-003", ids)
        self.assertIn("REDM-004", ids)
        self.assertIn("REDM-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_r4_redteam_regressions(self):
        with tempfile.TemporaryDirectory() as d:
            # Exporter sidecar ignored + SQLite + *_FILE + snapshot prerelease flagged
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n"
                    "  exporter:\n    image: prom/redmine-exporter:1.0.0\n"
                    "  redmine:\n    image: redmine:7.0.4-snapshot\n"
                    "    environment:\n      REDMINE_SECRET_KEY_BASE_FILE: /run/secrets/sk\n      REDMINE_DB_SQLITE: /data/db.sqlite3\n"
                )
            ids = [x.rule_id for x in audit_directory(d)]
            self.assertEqual(ids, ["REDM-002"])
