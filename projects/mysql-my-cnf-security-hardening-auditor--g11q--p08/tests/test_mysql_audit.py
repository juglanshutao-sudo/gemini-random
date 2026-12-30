import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mysql_audit import audit_my_cnf_text


class TestMysqlAuditV2(unittest.TestCase):
    def test_inline_comments_loose_prefix_and_versioned_section(self):
        cnf = """
[mysqld-8.0]
skip-grant-tables = 0 # disabled safely
loose-local-infile = 1 ; bad
bind-address = 127.0.0.1,0.0.0.0 # exposed second addr
require_secure_transport = ON # tls enforced
secure_file_priv = / # overly broad
tls_version = TLSv1.1,TLSv1.2
sql_mode = STRICT_TRANS_TABLES
"""
        rules = {f["rule"] for f in audit_my_cnf_text(cnf)}
        self.assertNotIn("MYS001", rules)
        self.assertIn("MYS002", rules)
        self.assertIn("MYS003", rules)
        self.assertNotIn("MYS004", rules)
        self.assertIn("MYS005", rules)
        self.assertIn("MYS008", rules)

    def test_hardened_my_cnf_clean(self):
        cnf = """
[mysqld]
bind-address = 127.0.0.1
local_infile = 0
require_secure_transport = ON
secure_file_priv = /var/lib/mysql-files
symbolic-links = 0
tls_version = TLSv1.2,TLSv1.3
sql_mode = STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION
"""
        self.assertEqual(audit_my_cnf_text(cnf), [])


if __name__ == "__main__":
    unittest.main()
