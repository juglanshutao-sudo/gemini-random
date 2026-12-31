import unittest
from src.rules import audit_directory


class TestMoodleAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("MOODLE-002", ids)
        self.assertIn("MOODLE-003", ids)
        self.assertIn("MOODLE-004", ids)
        self.assertIn("MOODLE-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])
