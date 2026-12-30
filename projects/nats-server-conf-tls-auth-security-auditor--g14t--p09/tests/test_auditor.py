import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_nats_conf, run_cli


class TestNatsAuditor(unittest.TestCase):
    def test_nested_tls_and_dollar_password_and_urls(self):
        cfg = """
        port: 4222
        http_port: 8222
        authorization {
            user: admin
            password: "$upersecretpassword"
            no_auth_user: guest
        }
        cluster {
            routes = ["nats-route://node2:6222"]
            tls {
                cert_file: "/etc/nats/c.pem"
                insecure: true
            }
        }
        jetstream {
            store_dir: "/data/js"
        }
        """
        ids = {f["rule_id"] for f in audit_nats_conf(cfg)}
        self.assertIn("NATS-TLS-001", ids)  # cluster TLS must not mask missing client TLS
        self.assertIn("NATS-TLS-002", ids)
        self.assertIn("NATS-AUTH-002", ids)  # $upersecretpassword caught!
        self.assertIn("NATS-AUTH-003", ids)
        self.assertIn("NATS-MON-001", ids)
        self.assertIn("NATS-JS-001", ids)

    def test_hardened_nats_with_loopback_http_and_nested_js(self):
        cfg = """
        port: 4222
        http: "127.0.0.1:8222"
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
            limits { max_ack_pending: 1000 }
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
            tf.write("port: 4222\nauthorization {}\n")
            path = tf.name
        self.assertEqual(run_cli("nats-server-auditor", audit_nats_conf, [path, "--format", "sarif", "--fail-on", "CRITICAL"]), 1)
        self.assertEqual(run_cli("nats-server-auditor", audit_nats_conf, ["/no/such/nats.conf"]), 2)
        Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
