import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_corefile, run_cli


class TestCoreDNSAuditor(unittest.TestCase):
    def test_single_line_and_acl_without_block(self):
        cfg = ".:53 { forward . 8.8.8.8 }\n"
        ids = {f["rule_id"] for f in audit_corefile(cfg)}
        self.assertIn("COREDNS-LOOP-001", ids)
        self.assertIn("COREDNS-REC-001", ids)

        cfg2 = """
        .:53 {
            loop
            cache 30
            acl {
                allow net 10.0.0.0/8
            }
            forward . tls://1.1.1.1 {
                tls_servername cloudflare-dns.com
            }
            forward corp.internal tls://9.9.9.9
            health
        }
        """
        ids2 = {f["rule_id"] for f in audit_corefile(cfg2)}
        self.assertIn("COREDNS-REC-002", ids2)
        self.assertIn("COREDNS-TLS-001", ids2)
        self.assertIn("COREDNS-BIND-002", ids2)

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
            tf.write(".:53 { forward . 8.8.8.8 }\n")
            path = tf.name
        self.assertEqual(run_cli("coredns-auditor", audit_corefile, [path, "--format", "sarif", "--fail-on", "HIGH"]), 1)
        self.assertEqual(run_cli("coredns-auditor", audit_corefile, ["/no/such/Corefile"]), 2)
        Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
