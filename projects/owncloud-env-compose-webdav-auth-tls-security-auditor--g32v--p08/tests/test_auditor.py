import tempfile
import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestOwnCloudAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened_fixtures(self):
        findings = audit_directory(ROOT / "fixtures/vulnerable")
        ids = {f.rule_id for f in findings}
        self.assertIn("OWNCLOUD-001", ids)
        self.assertIn("OWNCLOUD-007", ids)
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "critical"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])

    def test_redteam_php_comments_and_digest(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  oc:\n    image: owncloud/server:10.16.3@sha256:123456abcdef\n"
                "    environment:\n      - OWNCLOUD_ADMIN_PASSWORD=StrongPass!2026#99\n"
            )
            (p / "config.php").write_text(
                "<?php\n// 'auth.bruteforce.protection.enabled' => false,\n"
                "'overwriteprotocol' => 'http',\n"
            )
            findings = audit_directory(p)
            ids = {f.rule_id for f in findings}
            self.assertIn("OWNCLOUD-001", ids)
            self.assertIn("OWNCLOUD-004", ids)
            self.assertNotIn("OWNCLOUD-007", ids)


if __name__ == "__main__":
    unittest.main()
