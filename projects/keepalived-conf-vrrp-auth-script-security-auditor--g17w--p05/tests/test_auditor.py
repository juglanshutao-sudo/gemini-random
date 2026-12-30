import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_keepalived_conf


class TestKeepalivedAuditor(unittest.TestCase):
    def test_detects_insecure_keepalived(self):
        cfg = '''
        global_defs { router_id LB1 }
        vrrp_script chk_haproxy { script "/tmp/chk.sh" }
        vrrp_instance VI_1 {
            authentication {
                auth_type PASS
                auth_pass 1111
            }
        }
        '''
        ids = {f["rule_id"] for f in audit_keepalived_conf(cfg)}
        self.assertIn("KEEPALIVED-SCRIPT-001", ids)
        self.assertIn("KEEPALIVED-SCRIPT-002", ids)
        self.assertIn("KEEPALIVED-AUTH-001", ids)
        self.assertIn("KEEPALIVED-NET-001", ids)

    def test_hardened_keepalived_clean(self):
        cfg = '''
        global_defs {
            router_id LB1
            enable_script_security
            script_user keepalived_script
        }
        vrrp_script chk_haproxy { script "/usr/local/libexec/chk.sh" }
        vrrp_instance VI_1 {
            unicast_src_ip 10.0.0.10
            unicast_peer { 10.0.0.11 }
        }
        '''
        self.assertEqual(audit_keepalived_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
