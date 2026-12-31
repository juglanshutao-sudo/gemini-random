import io
import json
import os
import tempfile
import unittest
import warnings
from contextlib import redirect_stdout
from src.cli import main
from src.engine import is_weak_secret, parse_env_entries, parse_image_ref, parse_semver, version_tuple
from src.rules import audit_path

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestAuditor(unittest.TestCase):
    def test_vulnerable_fixture_detected(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always", ResourceWarning)
            findings = audit_path(os.path.join(BASE, "samples", "vulnerable"))
            self.assertEqual(len(w), 0, f"Unexpected ResourceWarnings: {w}")
        self.assertGreaterEqual(len(findings), 3)
        severities = {f.severity for f in findings}
        self.assertTrue("CRITICAL" in severities or "HIGH" in severities)

    def test_hardened_fixture_clean(self):
        findings = audit_path(os.path.join(BASE, "samples", "hardened"))
        self.assertEqual(findings, [], f"Unexpected findings in hardened fixture: {findings}")

    def test_sarif_and_exit_codes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main([os.path.join(BASE, "samples", "vulnerable"), "--format", "sarif", "--fail-on", "HIGH"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertIn("defaultConfiguration", sarif["runs"][0]["tool"]["driver"]["rules"][0])
        self.assertGreater(len(sarif["runs"][0]["results"]), 0)

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = main([os.path.join(BASE, "samples", "hardened"), "--format", "json", "--fail-on", "LOW"])
        self.assertEqual(rc2, 0)

    def test_r4_redteam_regressions(self):
        # 1. Prerelease semver ordering (0.27.2-rc.1 < 0.27.2)
        self.assertLess(parse_semver("0.27.2-rc.1"), version_tuple(0, 27, 2))
        self.assertIsNone(parse_semver("alpine3.19"))
        # 2. Image ref with registry port and @sha256 digest
        repo, tag, dig = parse_image_ref("registry.internal:5000/org/app:2.3.0@sha256:abcdef")
        self.assertEqual((repo, tag, dig), ("registry.internal:5000/org/app", "2.3.0", "sha256:abcdef"))
        # 3. High-entropy 48-char secret containing 'test' must NOT false-positive
        self.assertFalse(is_weak_secret("9f4c8e2a7b1d603e5a9f8c2b4d7e1a0ftestA9B8C7D6E5F4", 32))
        # 4. Inline compose environment: map & list parsing + comment stripping
        with tempfile.TemporaryDirectory() as td:
            yml = os.path.join(td, "docker-compose.yml")
            with open(yml, "w", encoding="utf-8") as f:
                f.write("services:\n  app:\n    # image: bad:0.0.1\n    environment:\n      DEBUG: true # inline\n      - SECRET_KEY=changeme\n")
            entries = dict((k, v) for _, k, v in parse_env_entries(yml))
            self.assertEqual(entries.get("DEBUG"), "true")
            self.assertEqual(entries.get("SECRET_KEY"), "changeme")


if __name__ == "__main__":
    unittest.main()
