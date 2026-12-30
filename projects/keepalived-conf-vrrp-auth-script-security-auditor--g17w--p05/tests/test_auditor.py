import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_keepalived_conf


class TestKeepalivedAuditorV2(unittest.TestCase):
    def test_red_team_bypasses_caught(self):
        cfg = """
        global_defs {
            script_user "root"
        }
        vrrp_script enable_script_security {
            script "/tmp/pwn.sh"
            user 0:0
        }
        vrrp_instance VI_1 {
            authentication {
                auth_type PASS
                auth_pass '1111'
            }
        }
        """
        ids = {f["rule_id"] for f in audit_keepalived_conf(cfg)}
        self.assertIn("KEEPALIVED-SCRIPT-001", ids)
        self.assertIn("KEEPALIVED-SCRIPT-002", ids)
        self.assertIn("KEEPALIVED-SCRIPT-003", ids)
        self.assertIn("KEEPALIVED-AUTH-001", ids)
        self.assertIn("KEEPALIVED-NET-001", ids)

    def test_hardened_with_nested_blocks_before_unicast_peer_clean(self):
        cfg = """
        global_defs {
            enable_script_security
            script_user keepalived_script
            vrrp_strict
        }
        vrrp_script chk {
            script "/usr/local/libexec/check_ha.sh"
        }
        vrrp_instance VI_1 {
            virtual_ipaddress {
                10.0.0.10/24
            }
            authentication {
                auth_type PASS
                auth_pass S3cur3Vrrp#9
            }
            unicast_peer {
                10.0.0.2
            }
        }
        """
        self.assertEqual(audit_keepalived_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
