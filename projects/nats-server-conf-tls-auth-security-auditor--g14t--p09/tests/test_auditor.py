import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_nats_conf, run_cli


class TestNatsAuditor(unittest.TestCase):
    def test_insecure_nats_conf(self):
        cfg = """
        port: 4222
        http_port: 8222
        authorization {
            user: admin
            password: "supersecretpassword"
            no_auth_user: guest
        }
        tls {
            cert_file: "/etc/nats/cert.pem"
            key_file: "/etc/nats/key.pem"
            insecure: true
            verify: false
            allow_non_tls: true
        }
        jetstream {
            store_dir: "/data/js"
        }
        """
        ids = {f["rule_id"] for f in audit_nats_conf(cfg)}
        for expected in ("NATS-AUTH-002", "NATS-AUTH-003", "NATS-TLS-002", "NATS-TLS-003", "NATS-TLS-004", "NATS-MON-001", "NATS-JS-001", "NATS-JS-002"):
            self.assertIn(expected, ids)

    def test_hardened_nats_conf(self):
        cfg = """
        port: 4222
        https_port: 8222
        authorization {
            users = [
                { user: "svc", password: "$2a$11$abcdefghijklmnopqrstuv" }
            ]
        }
        tls {
            cert_file: "/etc/nats/cert.pem"
            key_file: "/etc/nats/key.pem"
            verify: true
        }
        jetstream {
            store_dir: "/data/js"
            max_mem: 1G
            max_file: 10G
            cipher: "chachapoly"
            key: "$ENV_JS_KEY"
        }
        """
        self.assertEqual(audit_nats_conf(cfg), [])

    def test_cli_exit_codes(self):
        with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as tf:
            tf.write("port: 4222\n")
            path = tf.name
        self.assertEqual(run_cli("nats-server-auditor", audit_nats_conf, [path, "--format", "sarif", "--fail-on", "CRITICAL"]), 1)
        self.assertEqual(run_cli("nats-server-auditor", audit_nats_conf, ["/no/such/nats.conf"]), 2)
        Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
