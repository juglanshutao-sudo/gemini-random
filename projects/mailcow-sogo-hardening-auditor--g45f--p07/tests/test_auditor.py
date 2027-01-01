import json
import subprocess
import sys
import unittest
from pathlib import Path

from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestAuditor(unittest.TestCase):
    def test_insecure_example_triggers_primary_cve(self):
        findings = audit_directory(ROOT / "examples" / "insecure")
        ids = {f.rule_id for f in findings}
        self.assertIn("SOGO-CVE-2026-160795", ids)
        self.assertIn("DOCKER-PRIVILEGED", ids)

    def test_hardened_example_clean(self):
        findings = audit_directory(ROOT / "examples" / "hardened")
        self.assertEqual(findings, [])

    def test_cli_sarif_and_missing_dir(self):
        res = subprocess.run(
            [sys.executable, "src/cli.py", "examples/insecure", "--format", "sarif"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertIn(res.returncode, (0, 2))
        doc = json.loads(res.stdout)
        self.assertEqual(doc["version"], "2.1.0")
        self.assertGreater(len(doc["runs"][0]["results"]), 0)
        self.assertIn("partialFingerprints", doc["runs"][0]["results"][0])

        bad = subprocess.run(
            [sys.executable, "src/cli.py", "examples/does_not_exist"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(bad.returncode, 0)


if __name__ == "__main__":
    unittest.main()


class TestMailcowV2Regressions(unittest.TestCase):
    def test_compose_skip_sogo_and_prerelease_sogo(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  sogo:\n"
                "    image: mailcow/sogo:5.12.15-rc1\n"
                "    environment:\n"
                "      - SKIP_SOGO=y\n"
            )
            findings = audit_directory(p)
            self.assertNotIn("SOGO-CVE-2026-160795", {f.rule_id for f in findings})
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  sogo:\n"
                "    image: mailcow/sogo:5.12.15-rc1\n"
            )
            findings = audit_directory(p)
            self.assertIn("SOGO-CVE-2026-160795", {f.rule_id for f in findings})
