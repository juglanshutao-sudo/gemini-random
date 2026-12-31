import unittest
import json
from pathlib import Path
from src.rules import audit_directory
from src.engine import to_sarif, should_fail

ROOT = Path(__file__).resolve().parent.parent


class TestMauticAuditor(unittest.TestCase):
    def test_vulnerable_sample(self):
        findings = audit_directory(ROOT / "samples" / "vulnerable")
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("MAUTIC-CVE-2026-4776", rule_ids)
        self.assertGreaterEqual(len(findings), 4)
        self.assertTrue(should_fail(findings, "HIGH"))
        sarif = to_sarif("mautic-auditor", findings)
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
                '    image: mautic/mautic@sha256:0123456789abcdef\n'
                '    environment:\n'
                '      - MAUTIC_API_ENABLE_BASIC_AUTH="true"\n'
            )
            (p / 'docker-compose.yml').write_text(yaml_body, encoding='utf-8')
            findings = audit_directory(p)
            ids = {f.rule_id for f in findings}
            self.assertIn('MAUTIC-API-001', ids)
            self.assertFalse(any(i.endswith('-IMG-001') for i in ids))
            sarif = to_sarif('auditor', findings)
            score = sarif['runs'][0]['tool']['driver']['rules'][0]['properties']['security-severity']
            self.assertGreater(float(score), 0.0)
            proc = subprocess.run([sys.executable, str(ROOT / 'src' / 'cli.py'), str(p / 'does-not-exist')], capture_output=True)
            self.assertNotEqual(proc.returncode, 0)

if __name__ == "__main__":
    unittest.main()
