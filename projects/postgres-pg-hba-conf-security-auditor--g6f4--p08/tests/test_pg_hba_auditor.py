import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from pg_hba_auditor import audit_pg_hba, audit_postgresql_conf


class TestPgHbaAuditor(unittest.TestCase):
    def test_6col_netmask_noncanonical_cidr_and_replication_not_shadowed(self):
        hba = """
        include_if_exists extra.conf
        host all all 192.0.2.1/0 md5
        host all all 10.0.0.0 255.0.0.0 trust
        host replication repluser 10.0.1.0/24 scram-sha-256
        """
        findings = audit_pg_hba(hba)
        ids = {f.rule_id for f in findings}
        self.assertTrue({"PG001", "PG002", "PG003", "PG004"}.issubset(ids))
        # Ensure replication line (line 5) is NOT flagged as PG004
        self.assertFalse(any(f.rule_id == "PG004" and f.line == 5 for f in findings))

    def test_postgresql_conf_boolean_synonyms(self):
        conf = "ssl false\nfsync = 0\nlisten_addresses = '*'\n"
        ids = {f.rule_id for f in audit_postgresql_conf(conf)}
        self.assertEqual(ids, {"PG005", "PG006", "PG008"})


if __name__ == "__main__":
    unittest.main()
