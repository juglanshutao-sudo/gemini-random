import unittest
import tempfile
from pathlib import Path
from src.auditor import audit_target
from src.engine import exit_code_for

ROOT = Path(__file__).resolve().parents[1]


class TestOpenClawAuditorV2(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        v = audit_target(str(ROOT / "fixtures/vulnerable"))
        ids = {f.rule_id for f in v}
        self.assertTrue({"OCLAW-001", "OCLAW-002", "OCLAW-003", "OCLAW-004", "OCLAW-005", "OCLAW-006"}.issubset(ids))
        self.assertEqual(exit_code_for(v, "high"), 1)
        h = audit_target(str(ROOT / "fixtures/hardened"))
        self.assertEqual(h, [])

    def test_r4_bypasses_and_long_syntax_volumes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  openclaw:\n"
                "    image: ghcr.io/openclaw/openclaw:v2026.1.29-rc1\n"
                "    cap_add:\n"
                "      - SYS_ADMIN\n"
                "    volumes:\n"
                "      - type: bind\n"
                "        source: /run/docker.sock\n"
                "        target: /run/docker.sock\n"
                "        read_only: false\n"
                "    environment:\n"
                "      OPENCLAW_ALLOW_CUSTOM_PATH: yes\n"
                "      OPENCLAW_GATEWAY_TOKEN_FILE: ''\n",
                encoding="utf-8",
            )
            fs = audit_target(td)
            ids = {f.rule_id for f in fs}
            self.assertTrue({"OCLAW-001", "OCLAW-002", "OCLAW-003", "OCLAW-004", "OCLAW-005"}.issubset(ids))


if __name__ == "__main__":
    unittest.main()
