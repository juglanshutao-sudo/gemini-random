import os, tempfile, unittest
from src.rules import audit_directory


class TestKanboardAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("KANB-002", ids)
        self.assertIn("KANB-003", ids)
        self.assertIn("KANB-004", ids)
        self.assertIn("KANB-005", ids)
        self.assertIn("KANB-006", ids)
        self.assertIn("KANB-007", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_r4_wildcard_cidr_and_on_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n  kanboard:\n    image: kanboard/kanboard:v1.2.51\n"
                    "    environment:\n      REVERSE_PROXY_AUTH: \"on\"\n      TRUSTED_PROXY_NETWORKS: \"0.0.0.0/0\"\n"
                )
            ids = {x.rule_id for x in audit_directory(d)}
            self.assertIn("KANB-005", ids)
