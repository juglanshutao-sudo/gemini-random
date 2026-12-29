import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from pg_hba_auditor import audit_pg_hba, audit_postgresql_conf


class TestPgHbaAuditor(unittest.TestCase):
    def test_detects_trust_md5_wildcard_and_shadowing(self):
        hba = """
        local all postgres trust
        host all all 0.0.0.0/0 md5
        hostssl appdb appuser 10.0.1.0/24 scram-sha-256
        """
        ids = {f.rule_id for f in audit_pg_hba(hba)}
        for expected in ("PG001", "PG002", "PG003", "PG004"):
            self.assertIn(expected, ids)

    def test_postgresql_conf_hazards(self):
        conf = "ssl = off\nfsync = off\npassword_encryption = md5\n"
        ids = {f.rule_id for f in audit_postgresql_conf(conf)}
        self.assertEqual(ids, {"PG005", "PG006", "PG007"})


if __name__ == "__main__":
    unittest.main()
