import unittest
from pathlib import Path
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestCollaboraAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        bad = audit_directory(ROOT / "examples/insecure")
        ids = {f.rule_id for f in bad}
        self.assertIn("COLLABORA-CVE-2026-110447", ids)
        self.assertIn("DOCKER-PRIVILEGED", ids)
        self.assertIn("COLLABORA-PORT-9980-PUBLIC", ids)
        self.assertIn("COLLABORA-TLS-DISABLED", ids)
        self.assertIn("COLLABORA-WEAK-ADMIN-PASS", ids)
        good = audit_directory(ROOT / "examples/hardened")
        self.assertEqual(good, [])


if __name__ == "__main__":
    unittest.main()
