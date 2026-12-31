import os, tempfile, unittest
from src.rules import audit_directory


class TestGLPIAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("GLPI-002", ids)
        self.assertIn("GLPI-003", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_v12_0_0_and_env_file(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "prod.env"), "w") as f:
                f.write("GLPI_DB_PASSWORD=Zx9!mQ4@rT7#vN2$kP8&bL5\n")
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write("services:\n  glpi:\n    image: diouxx/glpi:12.0.0\n    env_file: [prod.env]\n")
            ids = {x.rule_id for x in audit_directory(d)}
            self.assertEqual(ids, {"GLPI-002"})
