import json
import sys
import tempfile
from pathlib import Path
import unittest
from io import StringIO
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_dovecot_conf, main


class TestDovecotAuditor(unittest.TestCase):
    def test_detects_bypasses_and_single_line_blocks(self):
        cfg = """
        ssl = off
        disable_plaintext_auth = no
        ssl_protocols = !SSLv2 TLSv1
        ssl_cipher_list = !aNULL+RC4:ADH-AES128-SHA
        auth_mechanisms = plain anonymous cram-md5
        auth_verbose_passwords = yes
        protocol imap { ssl = no }
        service imap-login {
          inet_listener imap {
            port = 143
          }
        }
        """
        rids = {f["rule_id"] for f in audit_dovecot_conf(cfg)}
        for expected in [
            "DOVECOT-TLS-001", "DOVECOT-AUTH-001", "DOVECOT-TLS-003",
            "DOVECOT-TLS-004", "DOVECOT-AUTH-002", "DOVECOT-AUTH-003",
            "DOVECOT-AUTH-004", "DOVECOT-NET-001",
        ]:
            self.assertIn(expected, rids)

    def test_hardened_config_clean_even_with_starttls_port_143(self):
        cfg = """
        ssl = required
        disable_plaintext_auth = yes
        ssl_min_protocol = TLSv1.2
        ssl_cipher_list = ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384
        ssl_cert = </etc/dovecot/fullchain.pem
        ssl_key = </etc/dovecot/privkey.pem
        auth_mechanisms = plain login
        service imap-login {
          inet_listener imap {
            port = 143
          }
        }
        """
        self.assertEqual(audit_dovecot_conf(cfg), [])

    def test_cli_sarif_and_fail_on(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dovecot.conf"
            p.write_text("ssl = no\n", encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf):
                rc = main([str(p), "--format", "sarif", "--fail-on", "CRITICAL"])
            self.assertEqual(rc, 1)
            sarif = json.loads(buf.getvalue())
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(sarif["runs"][0]["results"][0]["ruleId"], "DOVECOT-TLS-001")


if __name__ == "__main__":
    unittest.main()
