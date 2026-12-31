import unittest
from src.rules import audit_directory


class TestChamiloAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertEqual(ids, {"CHAM-002", "CHAM-003", "CHAM-004", "CHAM-005"})
        self.assertEqual(audit_directory("samples/hardened"), [])
