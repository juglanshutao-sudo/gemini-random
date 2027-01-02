import os, tempfile, unittest
from src.rules import audit_directory


class TestRoundcubeAuditor(unittest.TestCase):
    def test_samples(self):
        ids = {f.rule_id for f in audit_directory("samples/vulnerable")}
        self.assertIn("RCUBE-002", ids)
        self.assertIn("RCUBE-003", ids)
        self.assertIn("RCUBE-004", ids)
        self.assertIn("RCUBE-005", ids)
        self.assertEqual(audit_directory("samples/hardened"), [])

    def test_r4_multihost_tls_bypass_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "compose.yaml"), "w") as f:
                f.write(
                    "services:\n  roundcube:\n    image: roundcube/roundcubemail:1.6.20\n"
                    "    environment:\n      ROUNDCUBEMAIL_DES_KEY_FILE: /run/secrets/des\n"
                    "      ROUNDCUBEMAIL_DEFAULT_HOST: \"tls://good.example,imap.plain.example:143\"\n"
                )
            ids = {x.rule_id for x in audit_directory(d)}
            self.assertIn("RCUBE-004", ids)
