import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_chrony_conf


class TestChronyAuditor(unittest.TestCase):
    def test_detects_open_ntp_cmdallow_and_no_nts(self):
        cfg = """
        pool pool.ntp.org iburst
        allow 0.0.0.0/0
        cmdallow 10.0.0.0/8
        bindcmdaddress 0.0.0.0
        """
        rids = {f["rule_id"] for f in audit_chrony_conf(cfg)}
        for expected in ["CHRONY-AMP-001", "CHRONY-CMD-001", "CHRONY-NTS-001"]:
            self.assertIn(expected, rids)

    def test_hardened_chrony_nts_clean(self):
        cfg = """
        server time.cloudflare.com iburst nts
        allow 192.168.1.0/24
        bindcmdaddress 127.0.0.1
        bindcmdaddress ::1
        """
        self.assertEqual(audit_chrony_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
