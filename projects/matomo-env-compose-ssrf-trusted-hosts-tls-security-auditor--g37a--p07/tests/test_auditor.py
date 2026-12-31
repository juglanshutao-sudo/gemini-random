import os, tempfile, unittest
from src.rules import audit_directory


class TestMatomoAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("MATOMO-002", ids)
        self.assertIn("MATOMO-003", ids)
        self.assertIn("MATOMO-004", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_prerelease_and_env_tag_resolution(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, ".env"), "w") as f:
                f.write("MATOMO_TAG=5.11.3-rc.1\n")
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write("services:\n  matomo:\n    image: matomo:${MATOMO_TAG}\n    environment:\n      - MATOMO_DATABASE_PASSWORD=Tr8!kL9@pQ2#vX5$mZ7&wN4\n")
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertIn("MATOMO-002", ids)
