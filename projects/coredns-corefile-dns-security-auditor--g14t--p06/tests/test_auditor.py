import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_corefile, run_cli


class TestCoreDNSAuditor(unittest.TestCase):
    def test_insecure_corefile(self):
        cfg = """
        .:53 {
            errors
            forward . tls://1.1.1.1
            transfer {
                to *
            }
            prometheus :9153
        }
        """
        ids = {f["rule_id"] for f in audit_corefile(cfg)}
        for expected in ("COREDNS-LOOP-001", "COREDNS-REC-001", "COREDNS-AXFR-001", "COREDNS-BIND-001", "COREDNS-TLS-001", "COREDNS-PERF-001"):
            self.assertIn(expected, ids)

    def test_hardened_corefile(self):
        cfg = """
        .:53 {
            errors
            loop
            acl {
                allow net 10.0.0.0/8
                block
            }
            cache 30
            prometheus 127.0.0.1:9153
            forward . tls://1.1.1.1 {
                tls_servername cloudflare-dns.com
            }
        }
        """
        self.assertEqual(audit_corefile(cfg), [])

    def test_cli_exit_codes(self):
        with tempfile.NamedTemporaryFile("w", suffix=".Corefile", delete=False) as tf:
            tf.write(".:53 {\n  forward . 8.8.8.8\n}\n")
            path = tf.name
        self.assertEqual(run_cli("coredns-auditor", audit_corefile, [path, "--format", "sarif", "--fail-on", "HIGH"]), 1)
        self.assertEqual(run_cli("coredns-auditor", audit_corefile, ["/no/such/Corefile"]), 2)
        Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
