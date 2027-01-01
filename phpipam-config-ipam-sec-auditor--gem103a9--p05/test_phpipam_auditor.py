#!/usr/bin/env python3
import unittest
from phpipam_auditor import audit_phpipam_config

INSECURE = """<?php
$db['host'] = '10.0.1.50';
$db['user'] = 'phpipam';
$db['pass'] = 'ipamadmin';
$db['ssl'] = false;
$db['ssl_verify'] = false;
$debugging = true;
$api_allow_unsafe = true;
$api_crypt_encryption_library = 'mcrypt';
$cookie_samesite = 'None';
$allow_untested_php_versions = true;
$proxy_enabled = true;
$proxy_pass = 'secret123';
"""

HARDENED = """<?php
/* $debugging = true; $api_allow_unsafe = true; */
// $db['pass'] = 'ipamadmin';
$db['host'] = 'db.internal.example';
$db['user'] = 'phpipam';
$db['pass'] = getenv('PHPIPAM_DB_PASS');
$db['ssl'] = true;
$db['ssl_verify'] = true;
$debugging = false;
$api_allow_unsafe = false;
$api_crypt_encryption_library = 'openssl';
$cookie_samesite = 'Strict';
$allow_untested_php_versions = false;
"""

class TestPhpIpamAuditor(unittest.TestCase):
    def test_insecure_config_flags_all(self):
        res = audit_phpipam_config(INSECURE)
        ids = {f["rule_id"] for f in res["findings"]}
        for expected in ("PHPIPAM-001", "PHPIPAM-002", "PHPIPAM-003", "PHPIPAM-004",
                         "PHPIPAM-005", "PHPIPAM-006", "PHPIPAM-007", "PHPIPAM-008", "PHPIPAM-009"):
            self.assertIn(expected, ids)
        self.assertEqual(res["score"], 0)

    def test_hardened_config_clean_and_ignores_comments(self):
        res = audit_phpipam_config(HARDENED)
        self.assertEqual(res["finding_count"], 0)
        self.assertEqual(res["score"], 100)

    def test_missing_ssl_and_samesite(self):
        res = audit_phpipam_config("<?php\n$debugging = false;\n")
        ids = {f["rule_id"] for f in res["findings"]}
        self.assertIn("PHPIPAM-010", ids)
        self.assertIn("PHPIPAM-011", ids)

if __name__ == "__main__":
    unittest.main()
