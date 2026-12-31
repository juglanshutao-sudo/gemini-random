import unittest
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
