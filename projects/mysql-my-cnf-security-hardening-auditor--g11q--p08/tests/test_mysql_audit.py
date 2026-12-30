import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mysql_audit import audit_my_cnf_text


class TestMysqlAudit(unittest.TestCase):
    def test_insecure_my_cnf(self):
        cnf = """
[mysqld]
skip-grant-tables
local_infile = 1
bind-address = 0.0.0.0
require_secure_transport = OFF
secure_file_priv = ""
symbolic-links = 1
sql_mode = NO_ENGINE_SUBSTITUTION
"""
        rules = {f["rule"] for f in audit_my_cnf_text(cnf)}
        for r in ("MYS001", "MYS002", "MYS003", "MYS004", "MYS005", "MYS006", "MYS007"):
            self.assertIn(r, rules)

    def test_hardened_my_cnf(self):
        cnf = """
[mysqld]
bind-address = 127.0.0.1
local_infile = 0
require_secure_transport = ON
secure_file_priv = NULL
symbolic-links = 0
sql_mode = STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ENGINE_SUBSTITUTION
"""
        self.assertEqual(audit_my_cnf_text(cnf), [])


if __name__ == "__main__":
    unittest.main()
