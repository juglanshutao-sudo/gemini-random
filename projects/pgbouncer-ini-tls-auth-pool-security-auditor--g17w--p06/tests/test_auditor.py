import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_pgbouncer_ini


class TestPgBouncerAuditor(unittest.TestCase):
    def test_detects_trust_and_disabled_tls(self):
        cfg = '''
        [pgbouncer]
        listen_addr = *
        auth_type = trust
        client_tls_sslmode = disable
        server_tls_sslmode = allow
        admin_users = root
        '''
        ids = {f["rule_id"] for f in audit_pgbouncer_ini(cfg)}
        self.assertIn("PGBOUNCER-AUTH-001", ids)
        self.assertIn("PGBOUNCER-TLS-001", ids)
        self.assertIn("PGBOUNCER-NET-001", ids)
        self.assertIn("PGBOUNCER-ADMIN-001", ids)

    def test_hardened_pgbouncer_clean(self):
        cfg = '''
        [pgbouncer]
        listen_addr = 127.0.0.1
        auth_type = scram-sha-256
        client_tls_sslmode = verify-full
        server_tls_sslmode = verify-full
        admin_users = pgbouncer_admin
        '''
        self.assertEqual(audit_pgbouncer_ini(cfg), [])


if __name__ == "__main__":
    unittest.main()
