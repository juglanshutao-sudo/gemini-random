import unittest
from pathlib import Path
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestCasdoorAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        bad = audit_directory(ROOT / "examples/insecure")
        ids = {f.rule_id for f in bad}
        self.assertIn("CASDOOR-CVE-2026-52352", ids)
        self.assertIn("CASDOOR-DB-PUBLIC", ids)
        self.assertIn("CASDOOR-DEV-MODE", ids)
        self.assertIn("CASDOOR-WEAK-SALT", ids)
        self.assertEqual(audit_directory(ROOT / "examples/hardened"), [])


if __name__ == "__main__":
    unittest.main()
