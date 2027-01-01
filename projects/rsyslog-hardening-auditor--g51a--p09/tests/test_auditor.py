import unittest
from src.auditor import audit_rsyslog


class TestRsyslogAuditor(unittest.TestCase):
    def test_v2_mode0_bypass_and_logpath_no_fp(self):
        cfg = """# rsyslog_version: 8.2612.0-rc1
$PrivDropToUser syslog
module(load="imtcp" StreamDriver.Name="gtls" StreamDriver.Mode="0")
input(type="imtcp" port="6514")
*.* /var/log/omusrmsg-audit.log
"""
        ids = {f["rule_id"] for f in audit_rsyslog(cfg)}
        self.assertIn("RSYSLOG-CVE-2026-151656-151658-VERSION", ids)
        self.assertIn("RSYSLOG-REMOTE-NO-TLS", ids)
        self.assertNotIn("RSYSLOG-CVE-2026-151656-OMUSRMSG-LPE", ids)

    def test_hardened(self):
        cfg = """# rsyslog_version: 8.2612.0
$PrivDropToUser syslog
module(load="imtcp" StreamDriver.Name="gtls" StreamDriver.Mode="1" StreamDriver.AuthMode="x509/name")
input(type="imtcp" port="6514")
"""
        self.assertEqual(audit_rsyslog(cfg), [])


if __name__ == "__main__":
    unittest.main()
