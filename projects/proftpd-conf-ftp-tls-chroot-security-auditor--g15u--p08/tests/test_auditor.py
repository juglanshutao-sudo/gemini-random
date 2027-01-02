import json
import sys
import tempfile
from pathlib import Path
import unittest
from io import StringIO
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_proftpd_conf, main


class TestProftpdAuditor(unittest.TestCase):
    def test_catches_redteam_bypasses_and_scopes(self):
        cfg = """
        RootLogin on
        DefaultRoot /var/..
        TLSEngine on
        TLSRequired auth
        TLSProtocol TLSv1 TLSv1.1
        TLSCipherSuite !aNULL+RC4:ADH-AES128-SHA
        TLSOptions NoSessionReuseRequired
        <VirtualHost 10.0.0.5>
            TLSEngine off
        </VirtualHost>
        <Anonymous ~ftp>
          <Limit ALL>
            AllowAll
          </Limit>
        </Anonymous>
        """
        rids = {f["rule_id"] for f in audit_proftpd_conf(cfg)}
        for expected in [
            "PROFTPD-AUTH-001", "PROFTPD-CHROOT-002", "PROFTPD-TLS-001",
            "PROFTPD-TLS-002", "PROFTPD-TLS-003", "PROFTPD-TLS-004",
            "PROFTPD-TLS-005", "PROFTPD-ANON-001",
        ]:
            self.assertIn(expected, rids)

    def test_hardened_negated_tlsprotocol_no_false_positive(self):
        cfg = """
        DefaultRoot ~
        RootLogin off
        TLSEngine on
        TLSRequired on
        TLSProtocol ALL -SSLv2 -SSLv3 -TLSv1 -TLSv1.1
        TLSCipherSuite ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384
        """
        self.assertEqual(audit_proftpd_conf(cfg), [])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "proftpd.conf"
            p.write_text(cfg, encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf):
                rc = main([str(p), "--format", "sarif", "--fail-on", "HIGH"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
