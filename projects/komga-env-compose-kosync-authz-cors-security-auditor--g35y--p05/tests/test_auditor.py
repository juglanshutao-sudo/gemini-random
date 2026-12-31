import json, unittest
from pathlib import Path
from src.cli import main
from src.rules import audit_directory
from src.engine import to_sarif

ROOT = Path(__file__).resolve().parents[1]


class TestKomgaAuditor(unittest.TestCase):
    def test_vulnerable_detected(self):
        fs = audit_directory(ROOT / "samples/vulnerable")
        ids = {f.rule_id for f in fs}
        self.assertIn("KOMGA-002", ids)
        self.assertIn("KOMGA-003", ids)
        self.assertIn("KOMGA-004", ids)
        self.assertIn("KOMGA-005", ids)

    def test_hardened_clean(self):
        self.assertEqual(audit_directory(ROOT / "samples/hardened"), [])

    def test_sarif_and_fail_on(self):
        fs = audit_directory(ROOT / "samples/vulnerable")
        sarif = to_sarif("komga-security-auditor", fs, ROOT / "samples/vulnerable")
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertEqual(main([str(ROOT / "samples/vulnerable"), "--fail-on", "HIGH"]), 1)
        self.assertEqual(main([str(ROOT / "samples/hardened"), "--fail-on", "LOW"]), 0)


if __name__ == "__main__":
    unittest.main()
