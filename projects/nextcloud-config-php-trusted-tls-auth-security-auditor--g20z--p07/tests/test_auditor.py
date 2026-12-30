import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_nextcloud_config


class TestNextcloudAuditor(unittest.TestCase):
    def test_v2_quote_aware_and_bypasses(self):
        bad = """<?php
$CONFIG = [
  'trusted_domains' => [
    # comment with ] bracket should not truncate
    0 => '*.example.com',
  ],
  'debug' => 1,
  'allow_local_remote_servers' => '1',
  'overwriteprotocol' => 'http',
  'overwrite.cli.url' => 'http://cloud.example.com',
  'auth.bruteforce.protection.enabled' => false,
  'dbpassword' => 'weak123',
];
"""
        ids = {f["rule_id"] for f in audit_nextcloud_config(bad)}
        self.assertTrue({"NC-HOST-001", "NC-DBG-001", "NC-SSRF-001", "NC-TLS-001", "NC-TLS-002", "NC-AUTH-001", "NC-CRED-001"}.issubset(ids))

        # Strong password containing // must NOT be truncated (false-positive fix)
        good = """<?php
$CONFIG = [
  'trusted_domains' => ['cloud.example.com'],
  'debug' => false,
  'allow_local_remote_servers' => false,
  'overwriteprotocol' => 'https',
  'overwrite.cli.url' => 'https://cloud.example.com',
  'auth.bruteforce.protection.enabled' => true,
  'dbpassword' => 'Abcdef//123456789',
];
"""
        self.assertEqual(audit_nextcloud_config(good), [])


if __name__ == "__main__":
    unittest.main()
