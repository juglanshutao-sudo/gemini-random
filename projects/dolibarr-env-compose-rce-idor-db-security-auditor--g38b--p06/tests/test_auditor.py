import os, tempfile, unittest
from src.rules import audit_directory


class TestDolibarrAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("DOLI-002", ids)
        self.assertIn("DOLI-003", ids)
        self.assertIn("DOLI-004", ids)
        self.assertIn("DOLI-005", ids)
        self.assertIn("DOLI-006", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_r4_redteam_regressions(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n  dolibarr:\n    image: dolibarr/dolibarr:24.0.2\n"
                    "    environment:\n      DOLI_DB_PASSWORD_FILE: /run/secrets/doli_db\n"
                )
            self.assertEqual(audit_directory(d), [])
