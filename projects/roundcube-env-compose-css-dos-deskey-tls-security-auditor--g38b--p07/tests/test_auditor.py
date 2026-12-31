import unittest
from src.rules import audit_directory


class TestRoundcubeAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("RCUBE-002", ids)
        self.assertIn("RCUBE-004", ids)
        self.assertIn("RCUBE-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])
