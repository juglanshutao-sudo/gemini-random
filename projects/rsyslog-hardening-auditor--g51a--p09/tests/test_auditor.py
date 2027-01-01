import unittest
from src.auditor import audit_rsyslog


class TestRsyslogAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """# rsyslog_version: 8.2406.0
module(load="imudp")
input(type="imudp" port="514")
$ActionSendStreamDriverAuthMode anon
*.emerg :omusrmsg:*
"""
        ids = {f["rule_id"] for f in audit_rsyslog(cfg)}
        self.assertIn("RSYSLOG-CVE-2026-151656-151658-VERSION", ids)
        self.assertIn("RSYSLOG-CVE-2026-151656-OMUSRMSG-LPE", ids)
        self.assertIn("RSYSLOG-PLAINTEXT-UDP-LISTENER", ids)
        self.assertIn("RSYSLOG-TLS-ANON-AUTH", ids)
        self.assertIn("RSYSLOG-REMOTE-NO-TLS", ids)
        self.assertIn("RSYSLOG-NO-PRIVDROP", ids)

    def test_hardened(self):
        cfg = """# rsyslog_version: 8.2612.0
$PrivDropToUser syslog
$PrivDropToGroup syslog
module(load="imtcp" StreamDriver.Name="gtls" StreamDriver.Mode="1" StreamDriver.AuthMode="x509/name")
input(type="imtcp" port="6514")
"""
        self.assertEqual(audit_rsyslog(cfg), [])


if __name__ == "__main__":
    unittest.main()
