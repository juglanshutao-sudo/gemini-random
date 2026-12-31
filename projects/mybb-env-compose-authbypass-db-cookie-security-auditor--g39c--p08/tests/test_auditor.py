import unittest
from src.rules import audit_directory


class TestMyBBAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertEqual(ids, {"MYBB-002", "MYBB-003", "MYBB-004", "MYBB-005"})
        self.assertEqual(audit_directory("samples/hardened"), [])
