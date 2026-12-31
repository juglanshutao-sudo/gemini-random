import unittest
from src.rules import audit_directory


class TestKimaiAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertEqual(ids, {"KIMAI-002", "KIMAI-003", "KIMAI-004", "KIMAI-005", "KIMAI-006"})
        self.assertEqual(audit_directory("samples/hardened"), [])
