import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_nextcloud_config


class TestNextcloudAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """<?php
$CONFIG = array (
  'trusted_domains' => array (
    0 => 'cloud.example.com',
    1 => '*',
  ),
  'debug' => true,
  'allow_local_remote_servers' => true,
  'overwriteprotocol' => 'http',
  'dbpassword' => 'weak123',
);
"""
        ids = {f["rule_id"] for f in audit_nextcloud_config(bad)}
        self.assertTrue({"NC-HOST-001", "NC-DBG-001", "NC-SSRF-001", "NC-TLS-001", "NC-CRED-001"}.issubset(ids))

        good = """<?php
$CONFIG = [
  'trusted_domains' => ['cloud.example.com'],
  'debug' => false,
  'allow_local_remote_servers' => false,
  'overwriteprotocol' => 'https',
  'dbpassword' => getenv('NC_DB_PASS'),
];
"""
        self.assertEqual(audit_nextcloud_config(good), [])


if __name__ == "__main__":
    unittest.main()
