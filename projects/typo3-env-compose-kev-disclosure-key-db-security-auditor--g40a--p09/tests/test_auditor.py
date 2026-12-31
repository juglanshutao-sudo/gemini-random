import unittest
from pathlib import Path
from src.rules import audit_directory

class TestTYPO3Auditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"TYPO3-002", "TYPO3-003", "TYPO3-004", "TYPO3-005"}.issubset(vuln))
        self.assertEqual(hard, set())

if __name__ == "__main__":
    unittest.main()
