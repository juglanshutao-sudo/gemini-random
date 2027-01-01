import unittest
from pathlib import Path
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestTeleportAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        bad = audit_directory(ROOT / "examples/insecure")
        ids = {f.rule_id for f in bad}
        self.assertIn("TELEPORT-CVE-2026-150024", ids)
        self.assertIn("TELEPORT-CVE-2026-150025", ids)
        self.assertIn("TELEPORT-AUTH-PORT-PUBLIC", ids)
        self.assertIn("TELEPORT-SHARED-TMPDIR", ids)
        self.assertEqual(audit_directory(ROOT / "examples/hardened"), [])


if __name__ == "__main__":
    unittest.main()
