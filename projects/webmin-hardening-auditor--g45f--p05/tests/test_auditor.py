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
        self.assertIn("WEBMIN-CVE-2026-156569", ids)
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


class TestWebminV2Regressions(unittest.TestCase):
    def test_prerelease_long_ports_sarif_cve_and_no_fp_on_busybox(self) -> None:
        import tempfile
        from src.engine import to_sarif
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  webmin:\n"
                "    image: webmin/webmin:2.690-rc1\n"
                "    ports:\n"
                "      - target: 10000\n"
                "        published: 10000\n"
                "        host_ip: 0.0.0.0\n"
                "  helper:\n"
                "    image: busybox:1.36.1\n"
            )
            (p / "miniserv.conf").write_text("PAM_CONV=1\nPAMANY=root\n")
            findings = audit_directory(p)
            ids = {f.rule_id for f in findings}
            self.assertIn("WEBMIN-CVE-2026-156569", ids)
            self.assertIn("WEBMIN-PUBLIC-PORT", ids)
            self.assertIn("WEBMIN-PAM-ROOT-EXPOSURE", ids)
            # busybox must not trigger Webmin CVE
            self.assertEqual(sum(1 for f in findings if f.rule_id == "WEBMIN-CVE-2026-156569"), 1)
            sarif = to_sarif("webmin-auditor", findings)
            rules_by_id = {r["id"]: r for r in sarif["runs"][0]["tool"]["driver"]["rules"]}
            self.assertEqual(rules_by_id["WEBMIN-CVE-2026-156569"]["properties"]["cve"], "CVE-2026-156569")
