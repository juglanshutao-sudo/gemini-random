import json
import sys
import tempfile
from pathlib import Path
import unittest
from io import StringIO
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_named_conf, main


class TestBindAuditor(unittest.TestCase):
    def test_catches_acl_indirection_cidr_controls_tsig(self):
        cfg = """
        acl world { 0.0.0.0/0; };
        options {
            recursion yes;
            allow-recursion { world; };
            allow-transfer { ::/0; };
            allow-update { any; };
            dnssec-validation no;
        };
        controls {
            inet 0.0.0.0 port 953 allow { localhost; };
        };
        key "rndc-key" {
            algorithm hmac-md5;
        };
        """
        rids = {f["rule_id"] for f in audit_named_conf(cfg)}
        for expected in [
            "BIND-REC-001", "BIND-AXFR-001", "BIND-DDNS-001",
            "BIND-DNSSEC-001", "BIND-CTRL-001", "BIND-TSIG-001", "BIND-INFO-001",
        ]:
            self.assertIn(expected, rids)

    def test_negated_any_and_hardened_config_clean(self):
        cfg = """
        options {
            version none;
            recursion yes;
            allow-recursion { 10.0.0.0/8; !any; };
            allow-transfer { none; };
            allow-update { none; };
            dnssec-validation auto;
        };
        """
        self.assertEqual(audit_named_conf(cfg), [])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "named.conf"
            p.write_text(cfg, encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf):
                rc = main([str(p), "--format", "sarif", "--fail-on", "HIGH"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
