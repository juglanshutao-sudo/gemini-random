import unittest
from src.rules import audit_directory


class TestMatomoAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("MATOMO-002", ids)
        self.assertIn("MATOMO-003", ids)
        self.assertIn("MATOMO-004", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])
