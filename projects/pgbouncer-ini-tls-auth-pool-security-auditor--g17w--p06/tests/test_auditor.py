import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_pgbouncer_ini


class TestPgBouncerAuditorV2(unittest.TestCase):
    def test_red_team_ipv6_quoted_admin_and_db_password(self):
        cfg = """
        [databases]
        app = host=10.0.0.5 port=5432 user=app password=plaintext_secret
        [pgbouncer]
        listen_addr = [::]
        auth_type = trust
        client_tls_sslmode = disable
        server_tls_sslmode = prefer
        client_tls_protocols = tlsv1.0
        admin_users = postgres, "root"
        unix_socket_mode = 0777
        """
        ids = {f["rule_id"] for f in audit_pgbouncer_ini(cfg)}
        self.assertEqual(
            ids,
            {
                "PGBOUNCER-AUTH-001",
                "PGBOUNCER-TLS-001",
                "PGBOUNCER-TLS-002",
                "PGBOUNCER-TLS-003",
                "PGBOUNCER-NET-001",
                "PGBOUNCER-ADMIN-001",
                "PGBOUNCER-DB-001",
                "PGBOUNCER-SOCK-001",
            },
        )

    def test_unix_socket_only_hardened_no_false_positive(self):
        cfg = """
        [pgbouncer]
        auth_type = scram-sha-256
        server_tls_sslmode = verify-full
        admin_users = pgbouncer_ops
        unix_socket_mode = 0700
        """
        self.assertEqual(audit_pgbouncer_ini(cfg), [])


if __name__ == "__main__":
    unittest.main()
