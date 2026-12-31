import os, tempfile, unittest
from src.rules import audit_directory


class TestCactiAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("CACTI-002", ids)
        self.assertIn("CACTI-003", ids)
        self.assertIn("CACTI-004", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_prerelease_and_loopback_range(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write("services:\n  cacti:\n    image: scline/cacti:1.2.31-rc.1\n    environment:\n      - DB_PASS=Qp4!wR8@nM2#xV6$tK9&yJ3\n    ports:\n      - 127.0.0.10:8080:80\n")
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertEqual(ids, {"CACTI-002"})
