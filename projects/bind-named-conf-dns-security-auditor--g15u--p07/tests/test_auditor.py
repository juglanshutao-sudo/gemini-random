import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_named_conf


class TestBindAuditor(unittest.TestCase):
    def test_insecure_named_conf(self):
        cfg = """
        options {
            recursion yes;
            allow-recursion { any; };
            allow-transfer { any; };
            allow-update { any; };
            dnssec-validation no;
        };
        """
        rids = {f["rule_id"] for f in audit_named_conf(cfg)}
        self.assertIn("BIND-REC-001", rids)
        self.assertIn("BIND-AXFR-001", rids)
        self.assertIn("BIND-DDNS-001", rids)
        self.assertIn("BIND-DNSSEC-001", rids)
        self.assertIn("BIND-INFO-001", rids)

    def test_hardened_named_conf_clean(self):
        cfg = """
        /* Hardened BIND 9 config */
        options {
            version "none";
            recursion no;
            allow-transfer { none; };
            allow-update { none; };
            dnssec-validation auto;
        };
        """
        self.assertEqual(audit_named_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
