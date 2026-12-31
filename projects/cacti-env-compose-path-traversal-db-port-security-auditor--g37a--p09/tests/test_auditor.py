import unittest
from src.rules import audit_directory


class TestCactiAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("CACTI-002", ids)
        self.assertIn("CACTI-003", ids)
        self.assertIn("CACTI-004", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])
