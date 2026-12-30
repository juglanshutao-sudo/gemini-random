import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_chrony_conf


class TestChronyAuditor(unittest.TestCase):
    def test_detects_split_wildcard_non_loopback_bind_and_mixed_plaintext_pool(self):
        cfg = '''
        server time.cloudflare.com iburst nts
        pool pool.ntp.org iburst
        allow 0.0.0.0/1
        bindcmdaddress 10.0.0.5
        nocerttimecheck 1
        '''
        ids = {f["rule_id"] for f in audit_chrony_conf(cfg)}
        self.assertIn("CHRONY-AMP-001", ids)
        self.assertIn("CHRONY-CMD-001", ids)
        self.assertIn("CHRONY-NTS-001", ids)

    def test_hardened_chrony_with_loopback_cidr_clean(self):
        cfg = '''
        server time.cloudflare.com iburst nts
        allow 10.0.0.0/8
        cmdallow 127.0.0.1/32
        cmdallow ::1/128
        bindcmdaddress 127.0.0.1
        bindcmdaddress ::1
        '''
        self.assertEqual(audit_chrony_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
