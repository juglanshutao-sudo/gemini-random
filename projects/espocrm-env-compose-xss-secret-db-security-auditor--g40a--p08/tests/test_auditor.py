import unittest
from pathlib import Path
from src.rules import audit_directory

class TestEspoCRMAuditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"ESPO-002", "ESPO-003", "ESPO-004", "ESPO-005"}.issubset(vuln))
        self.assertEqual(hard, set())

if __name__ == "__main__":
    unittest.main()
