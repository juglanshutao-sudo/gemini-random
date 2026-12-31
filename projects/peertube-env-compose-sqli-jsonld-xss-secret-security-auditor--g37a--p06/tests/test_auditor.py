import unittest
from src.rules import audit_directory


class TestPeerTubeAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("PT-002", ids)
        self.assertIn("PT-003", ids)
        self.assertIn("PT-004", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])
