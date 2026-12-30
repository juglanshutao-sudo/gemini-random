import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_dovecot_conf


class TestDovecotAuditor(unittest.TestCase):
    def test_insecure_config_detected(self):
        cfg = """
        ssl = no
        disable_plaintext_auth = no
        ssl_min_protocol = TLSv1
        ssl_cipher_list = ALL:RC4:MD5
        auth_mechanisms = plain anonymous cram-md5
        auth_debug_passwords = yes
        service imap-login {
          inet_listener imap {
            port = 143
          }
        }
        """
        rids = {f["rule_id"] for f in audit_dovecot_conf(cfg)}
        self.assertIn("DOVECOT-TLS-001", rids)
        self.assertIn("DOVECOT-AUTH-001", rids)
        self.assertIn("DOVECOT-TLS-003", rids)
        self.assertIn("DOVECOT-TLS-004", rids)
        self.assertIn("DOVECOT-AUTH-002", rids)
        self.assertIn("DOVECOT-LOG-001", rids)
        self.assertIn("DOVECOT-NET-001", rids)

    def test_hardened_config_clean(self):
        cfg = """
        ssl = required
        disable_plaintext_auth = yes
        ssl_min_protocol = TLSv1.2
        ssl_cipher_list = HIGH:!aNULL:!MD5:!RC4
        ssl_prefer_server_ciphers = yes
        auth_mechanisms = plain login
        service imap-login {
          inet_listener imap {
            port = 0
          }
          inet_listener imaps {
            port = 993
            ssl = yes
          }
        }
        """
        self.assertEqual(audit_dovecot_conf(cfg), [])

    def test_sarif_cli(self):
        script = Path(__file__).resolve().parent.parent / "src" / "auditor.py"
        with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as f:
            f.write("ssl = no\n")
            fname = f.name
        r = subprocess.run([sys.executable, str(script), fname, "--format", "sarif"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertEqual(data["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
