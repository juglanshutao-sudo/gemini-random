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
                "ENCRYPTION_KEY=g1h2i3j4k5l6m7n8o9p0q1r2s3t4u5v6\n"
                "AUTH_SECRET=00000000000000000000000000012345\n", encoding="utf-8"
            )
            (p / "docker-compose.yml").write_text(
                "services:\n  infisical:\n    image: infisical/infisical:v0.161.1@sha256:abcdef0123456789\n    ports:\n      - \"[::1]:8080-8081:8080-8081\"\n", encoding="utf-8"
            )
            ids = {f.rule_id for f in audit_deployment(p / "docker-compose.yml", p / ".env")}
            self.assertIn("CRYPTO-001", ids)
            self.assertIn("CRYPTO-002", ids)
            self.assertNotIn("IMG-001", ids)
            self.assertNotIn("NET-001", ids)


if __name__ == "__main__":
    unittest.main()
