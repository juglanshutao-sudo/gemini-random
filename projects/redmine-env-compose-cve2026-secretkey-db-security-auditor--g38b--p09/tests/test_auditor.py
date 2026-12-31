import unittest
from src.rules import audit_directory


class TestRedmineAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("REDM-002", ids)
        self.assertIn("REDM-003", ids)
        self.assertIn("REDM-004", ids)
        self.assertIn("REDM-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])
