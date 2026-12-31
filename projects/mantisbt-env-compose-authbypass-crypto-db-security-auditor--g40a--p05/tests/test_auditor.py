import unittest
from pathlib import Path
from src.rules import audit_directory

class TestMantisBTAuditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"MANTIS-002", "MANTIS-003", "MANTIS-004", "MANTIS-005"}.issubset(vuln))
        self.assertEqual(hard, set())

if __name__ == "__main__":
    unittest.main()
