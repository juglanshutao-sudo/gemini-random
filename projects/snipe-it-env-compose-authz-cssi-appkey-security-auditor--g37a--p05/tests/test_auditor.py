import os, tempfile, unittest
from src.rules import audit_directory


class TestSnipeAuditor(unittest.TestCase):
    def test_samples(self):
        v = audit_directory("samples/vulnerable")
        ids = {f.rule_id for f in v}
        self.assertIn("SNIPE-002", ids)
        self.assertIn("SNIPE-003", ids)
        self.assertIn("SNIPE-004", ids)
        self.assertIn("SNIPE-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_r4_redteam_regressions(self):
        with tempfile.TemporaryDirectory() as d:
            # compose.yaml + map syntax base64 APP_KEY + sidecar DB + unresolved var + low entropy
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n"
                    "  snipe-db:\n    image: mariadb:11.4\n"
                    "  snipeit:\n    image: snipe/snipe-it:v8.8.4\n"
                    "    environment:\n"
                    "      APP_KEY: \"base64:xK9mN2pQ5rT8vW1yZ4aB7cD0eF3gH6iJ9kL2mN5oP8s=\"\n"
                )
            self.assertEqual(audit_directory(d), [])

        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n  snipeit:\n    image: snipe/snipe-it:v8.8.4\n"
                    "    environment:\n      - APP_KEY=${UNDEFINED_LONG_SECRET_KEY_VARIABLE_NAME}\n"
                )
            ids = {x.rule_id for x in audit_directory(d)}
            self.assertIn("SNIPE-004", ids)
