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
        self.assertIn("ZITADEL-CVE-2026-155597", ids)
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


class TestZitadelV2Regressions(unittest.TestCase):
    def test_two_part_tag_and_sarif_cve(self) -> None:
        import tempfile
        from src.engine import to_sarif
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  zitadel:\n"
                "    image: ghcr.io/zitadel/zitadel:v4.21\n"
                "  sidecar:\n"
                "    image: busybox:1.36.1\n"
            )
            findings = audit_directory(p)
            ids = {f.rule_id for f in findings}
            self.assertIn("ZITADEL-IMG-UNPINNED", ids)
            self.assertIn("ZITADEL-CVE-2026-155592", ids)
            sarif = to_sarif("zitadel-auditor", findings)
            rules_by_id = {r["id"]: r for r in sarif["runs"][0]["tool"]["driver"]["rules"]}
            self.assertEqual(rules_by_id["ZITADEL-CVE-2026-155592"]["properties"]["cve"], "CVE-2026-155592")
