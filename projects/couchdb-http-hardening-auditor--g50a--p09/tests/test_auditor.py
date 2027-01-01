import unittest
from src.auditor import audit_couchdb


class TestCouchDBAuditor(unittest.TestCase):
    def test_insecure(self):
        ini = """; couchdb_version: 3.5.3
[chttpd]
bind_address = 0.0.0.0
require_valid_user = false
max_http_request_size = 4294967296

[admins]
admin = password123
"""
        ids = {f["rule_id"] for f in audit_couchdb(ini)}
        self.assertIn("COUCHDB-CVE-2026-147205-147198", ids)
        self.assertIn("COUCHDB-WILDCARD-BIND", ids)
        self.assertIn("COUCHDB-UNAUTH-ACCESS", ids)
        self.assertIn("COUCHDB-LARGE-HTTP-LIMIT", ids)
        self.assertIn("COUCHDB-PLAINTEXT-ADMIN", ids)

    def test_hardened(self):
        ini = """; couchdb_version: 3.5.4
[chttpd]
bind_address = 127.0.0.1
require_valid_user = true
max_http_request_size = 16777216

[admins]
admin = -pbkdf2-abc123def456,salt999,10000
"""
        self.assertEqual(audit_couchdb(ini), [])


if __name__ == "__main__":
    unittest.main()
