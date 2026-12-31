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
                "NEXTAUTH_SECRET=012345abcdef012345abcdef012345ab\n"
                "OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING=1 # inline\n"
                "CRAWLER_ENABLE_ADBLOCKER=true\n"
                "CRAWLER_ALLOWED_INTERNAL_HOSTNAMES=169.254.169.254\n", encoding="utf-8"
            )
            (p / "docker-compose.yml").write_text(
                "services:\n  web:\n    image: ghcr.io/karakeep-app/karakeep:nightly\n    ports:\n      - target: 3000\n        published: 3000\n        host_ip: 0.0.0.0\n", encoding="utf-8"
            )
            ids = {f.rule_id for f in audit_deployment(p / "docker-compose.yml", p / ".env")}
            for expected in ("IMG-001", "CRYPTO-001", "AUTH-002", "AUTH-003", "SSRF-001", "NET-001"):
                self.assertIn(expected, ids)


if __name__ == "__main__":
    unittest.main()
