import unittest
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
