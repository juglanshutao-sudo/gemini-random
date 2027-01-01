import unittest
from auditor import audit_maddy_conf, strip_comments

class TestMaddyAuditor(unittest.TestCase):
    def test_vulnerable_conf(self):
        cfg = """
        hostname mx.example.org
        tls off
        submission tcp://0.0.0.0:587 {
            insecure_auth yes
        }
        imap tcp://0.0.0.0:143 {
            insecure_auth yes
        }
        """
        ids = {f.rule_id for f in audit_maddy_conf(cfg)}
        self.assertTrue({"MD-001", "MD-002", "MD-003", "MD-004", "MD-005", "MD-006", "MD-007"}.issubset(ids))

    def test_hardened_conf(self):
        cfg = """
        hostname mail.contoso.net
        tls file /etc/maddy/fullchain.pem /etc/maddy/privkey.pem
        submission tls://0.0.0.0:465 {
            auth &local_authdb
            insecure_auth no
            modify { dkim }
        }
        smtp tcp://0.0.0.0:25 {
            check { spf; dmarc }
        }
        imap tls://0.0.0.0:993 {
            auth &local_authdb
        }
        """
        self.assertEqual(audit_maddy_conf(cfg), [])

    def test_cross_block_masking_and_hostname_substrings(self):
        cfg = """
        hostname dkim-spf-dmarc.contoso.net
        submission tcp://0.0.0.0:587 {
            tls file /etc/maddy/cert.pem /etc/maddy/key.pem
        }
        imap tcp://0.0.0.0:143 {
            auth &local_authdb
        }
        """
        ids = {f.rule_id for f in audit_maddy_conf(cfg)}
        self.assertEqual(ids, {"MD-003", "MD-005", "MD-006", "MD-007"})

    def test_escaped_quote_comment(self):
        lines = strip_comments('banner "say \\"hi\\" # still inside" # real comment')
        self.assertEqual(lines, ['banner "say \\"hi\\" # still inside"'])

if __name__ == "__main__":
    unittest.main()
