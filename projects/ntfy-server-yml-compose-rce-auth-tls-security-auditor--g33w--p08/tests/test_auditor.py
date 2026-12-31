import unittest
import tempfile
from pathlib import Path
from src.auditor import audit_target
from src.engine import exit_code_for

ROOT = Path(__file__).resolve().parents[1]


class TestNtfyAuditorV2(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        v = audit_target(str(ROOT / "fixtures/vulnerable"))
        ids = {f.rule_id for f in v}
        self.assertTrue({"NTFY-001", "NTFY-002", "NTFY-003", "NTFY-004", "NTFY-005"}.issubset(ids))
        self.assertEqual(exit_code_for(v, "high"), 1)
        # Verify exact YAML line numbers in server.yml (not hardcoded 1)
        yml_lines = [f.line for f in v if f.file.endswith("server.yml")]
        self.assertTrue(any(ln > 1 for ln in yml_lines))
        h = audit_target(str(ROOT / "fixtures/hardened"))
        self.assertEqual(h, [])

    def test_r4_command_flags_and_prerelease(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  ntfy:\n"
                "    image: binwiederhier/ntfy:v2.22.0-rc1\n"
                "    command: ['serve', '--auth-default-access', 'read-write', '--enable-signup', '--base-url', 'http://ntfy.local']\n",
                encoding="utf-8",
            )
            fs = audit_target(td)
            ids = {f.rule_id for f in fs}
            self.assertTrue({"NTFY-001", "NTFY-002", "NTFY-003", "NTFY-004"}.issubset(ids))


if __name__ == "__main__":
    unittest.main()
