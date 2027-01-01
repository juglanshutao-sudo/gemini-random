import unittest
from pathlib import Path
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestFleetDMAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        bad = audit_directory(ROOT / "examples/insecure")
        ids = {f.rule_id for f in bad}
        self.assertIn("FLEET-CVE-2026-130762", ids)
        self.assertIn("FLEET-WEAK-JWT-KEY", ids)
        self.assertIn("FLEET-TLS-DISABLED", ids)
        self.assertIn("FLEET-BACKEND-PUBLIC", ids)
        self.assertEqual(audit_directory(ROOT / "examples/hardened"), [])


if __name__ == "__main__":
    unittest.main()
