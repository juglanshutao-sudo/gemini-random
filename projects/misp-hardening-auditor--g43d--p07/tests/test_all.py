import unittest
import json
from pathlib import Path
from src.rules import audit_directory
from src.engine import to_sarif, should_fail

ROOT = Path(__file__).resolve().parent.parent


class TestMISPAuditor(unittest.TestCase):
    def test_vulnerable_sample(self):
        findings = audit_directory(ROOT / "samples" / "vulnerable")
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("MISP-CVE-2026-39962", rule_ids)
        self.assertGreaterEqual(len(findings), 4)
        self.assertTrue(should_fail(findings, "HIGH"))
        sarif = to_sarif("misp-auditor", findings)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertEqual(len(sarif["runs"][0]["results"]), len(findings))
        self.assertGreater(len(sarif["runs"][0]["tool"]["driver"]["rules"]), 0)

    def test_hardened_sample(self):
        findings = audit_directory(ROOT / "samples" / "hardened")
        self.assertEqual(findings, [], f"Unexpected findings on hardened sample: {findings}")
        self.assertFalse(should_fail(findings, "LOW"))


    def test_v2_inline_compose_env_and_digest_pin(self):
        import tempfile, subprocess, sys
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            yaml_body = (
                'services:\n'
                '  app:\n'
                '    image: ghcr.io/misp/misp-docker/misp-core@sha256:0123456789abcdef\n'
                '    environment:\n'
                '      - MISP_APACHE_LDAP_AUTH="true"\n'
            )
            (p / 'docker-compose.yml').write_text(yaml_body, encoding='utf-8')
            findings = audit_directory(p)
            ids = {f.rule_id for f in findings}
            self.assertIn('MISP-LDAP-001', ids)
            self.assertFalse(any(i.endswith('-IMG-001') for i in ids))
            sarif = to_sarif('auditor', findings)
            score = sarif['runs'][0]['tool']['driver']['rules'][0]['properties']['security-severity']
            self.assertGreater(float(score), 0.0)
            proc = subprocess.run([sys.executable, str(ROOT / 'src' / 'cli.py'), str(p / 'does-not-exist')], capture_output=True)
            self.assertNotEqual(proc.returncode, 0)

if __name__ == "__main__":
    unittest.main()
