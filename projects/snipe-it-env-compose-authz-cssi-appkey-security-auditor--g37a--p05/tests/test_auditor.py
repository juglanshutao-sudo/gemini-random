import os, tempfile, unittest
from src.rules import audit_directory


class TestSnipeAuditor(unittest.TestCase):
    def test_samples(self):
        v = audit_directory("samples/vulnerable")
        ids = {f.rule_id for f in v}
        self.assertIn("SNIPE-002", ids)
        self.assertIn("SNIPE-004", ids)
        self.assertIn("SNIPE-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_prerelease_still_vulnerable(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "docker-compose.yml"), "w") as f:
                f.write("services:\n  snipeit:\n    image: snipe/snipe-it:v8.8.4-rc.1\n    environment:\n      APP_KEY: base64:K9pL2mN8qR5tV1wX4yZ7aB0cD3eF6gH9iJ2kL5mN8oP=\n")
            ids = {x.rule_id for x in audit_directory(d)}
            self.assertIn("SNIPE-003", ids)
