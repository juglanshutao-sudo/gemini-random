import unittest
from pathlib import Path
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestProxmoxAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        bad = audit_directory(ROOT / "examples/insecure")
        ids = {f.rule_id for f in bad}
        self.assertIn("PVE-CVE-2026-157312-SPICETERM", ids)
        self.assertIn("PVE-CVE-2026-157312-VNCTERM", ids)
        self.assertIn("PVE-CVE-2026-137688-QEMU", ids)
        self.assertIn("PVE-CVE-2026-158251-SDN", ids)
        self.assertIn("PVE-EOL-VE8", ids)
        self.assertIn("PVE-CONSOLE-API-PUBLIC", ids)
        self.assertEqual(audit_directory(ROOT / "examples/hardened"), [])


if __name__ == "__main__":
    unittest.main()
