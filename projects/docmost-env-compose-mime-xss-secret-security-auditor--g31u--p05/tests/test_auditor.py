import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_deployment


class TestAuditor(unittest.TestCase):
    def setUp(self):
        self.base = Path(__file__).resolve().parent.parent

    def test_vulnerable_detected(self):
        fs = audit_deployment(self.base / "examples/vulnerable-compose.yml", self.base / "examples/vulnerable.env")
        self.assertTrue(any(f.rule_id == "CVE-001" for f in fs))
        self.assertTrue(any(f.severity == "CRITICAL" for f in fs))

    def test_hardened_clean(self):
        fs = audit_deployment(self.base / "examples/hardened-compose.yml", self.base / "examples/hardened.env")
        self.assertEqual(len(fs), 0, f"Unexpected findings on hardened config: {fs}")

    def test_sarif_and_exit_code(self):
        proc = subprocess.run(
            [sys.executable, str(self.base / "src/auditor.py"),
             "--compose", str(self.base / "examples/vulnerable-compose.yml"),
             "--env", str(self.base / "examples/vulnerable.env"),
             "--format", "sarif", "--fail-on", "HIGH"],
            capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn('"version": "2.1.0"', proc.stdout)

    def test_v2_redteam_bypasses_blocked(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / ".env").write_text(
                "DOCMOST_VER=0.25.3\n"
                "APP_SECRET=abcdef # comment padding to exceed 32 chars easily\n"
                "FILE_UPLOAD_SIZE_LIMIT=1tb\n"
                "DISABLE_TELEMETRY=true\n", encoding="utf-8"
            )
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  docmost:\n"
                "    image: docmost/docmost:${DOCMOST_VER}\n"
                "    user: \"0:1000\" # root uid\n"
                "    privileged: true\n"
                "    cap_add: [SYS_ADMIN]\n"
                "    ports: [\"3000:3000\"]\n"
                "    volumes:\n"
                "      - type: bind\n"
                "        source: /proc\n"
                "        target: /host/proc\n", encoding="utf-8"
            )
            ids = {f.rule_id for f in audit_deployment(p / "docker-compose.yml", p / ".env")}
            for expected in ("CVE-001", "CRYPTO-001", "DOS-001", "CTR-001", "CTR-002", "CTR-003", "CTR-004", "NET-001"):
                self.assertIn(expected, ids)


if __name__ == "__main__":
    unittest.main()
