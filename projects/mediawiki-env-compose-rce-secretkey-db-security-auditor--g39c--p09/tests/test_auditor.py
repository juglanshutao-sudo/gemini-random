import unittest
from src.rules import audit_directory


class TestMediaWikiAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertEqual(ids, {"MW-002", "MW-003", "MW-004", "MW-005"})
        self.assertEqual(audit_directory("samples/hardened"), [])
