import unittest
from src.rules import audit_directory


class TestLibreNMSAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertEqual(ids, {"LNMS-002", "LNMS-003", "LNMS-004", "LNMS-005"})
        self.assertEqual(audit_directory("samples/hardened"), [])
