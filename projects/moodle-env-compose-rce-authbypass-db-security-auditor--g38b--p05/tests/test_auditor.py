import os, tempfile, unittest
from src.rules import audit_directory


class TestMoodleAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("MOODLE-002", ids)
        self.assertIn("MOODLE-003", ids)
        self.assertIn("MOODLE-004", ids)
        self.assertIn("MOODLE-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_r4_redteam_regressions(self):
        with tempfile.TemporaryDirectory() as d:
            # Quoted env item + prerelease -a1 + custom moodle-nginx image
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n"
                    "  moodle:\n    image: myorg/moodle-nginx:5.1.2-a1\n"
                    "    environment:\n      - \"MOODLE_PASSWORD=admin\"\n      - \"MOODLE_DATABASE_PASSWORD=1234567890abcdef\"\n"
                )
            ids = {x.rule_id for x in audit_directory(d)}
            self.assertIn("MOODLE-002", ids)
            self.assertIn("MOODLE-003", ids)
            self.assertIn("MOODLE-004", ids)

        with tempfile.TemporaryDirectory() as d:
            # Docker *_FILE secret should not false-positive
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n  moodle:\n    image: bitnami/moodle:5.1.2\n"
                    "    environment:\n      MOODLE_DATABASE_PASSWORD_FILE: /run/secrets/db_pw\n"
                )
            self.assertEqual(audit_directory(d), [])
