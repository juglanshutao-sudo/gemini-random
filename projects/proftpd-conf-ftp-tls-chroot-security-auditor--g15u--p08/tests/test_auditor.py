import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_proftpd_conf


class TestProftpdAuditor(unittest.TestCase):
    def test_insecure_proftpd(self):
        cfg = """
        RootLogin on
        ServerIdent on "ProFTPD 1.3.8"
        TLSProtocol SSLv3 TLSv1
        TLSCipherSuite ALL:RC4
        <Anonymous ~ftp>
          AllowOverwrite on
          <Limit WRITE>
            AllowAll
          </Limit>
        </Anonymous>
        """
        rids = {f["rule_id"] for f in audit_proftpd_conf(cfg)}
        self.assertIn("PROFTPD-AUTH-001", rids)
        self.assertIn("PROFTPD-CHROOT-002", rids)
        self.assertIn("PROFTPD-TLS-002", rids)
        self.assertIn("PROFTPD-TLS-003", rids)
        self.assertIn("PROFTPD-TLS-004", rids)
        self.assertIn("PROFTPD-ANON-001", rids)
        self.assertIn("PROFTPD-ANON-002", rids)

    def test_hardened_proftpd_clean(self):
        cfg = """
        RootLogin off
        DefaultRoot ~
        ServerIdent off
        TLSEngine on
        TLSRequired on
        TLSProtocol TLSv1.2 TLSv1.3
        TLSCipherSuite HIGH:!aNULL:!MD5:!RC4
        """
        self.assertEqual(audit_proftpd_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
