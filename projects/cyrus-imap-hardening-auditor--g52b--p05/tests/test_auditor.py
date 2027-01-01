import unittest
from src.auditor import audit_cyrus


class TestCyrusAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        with open("examples/insecure_imapd.conf", encoding="utf-8") as f:
            ids = {x["rule_id"] for x in audit_cyrus(f.read())}
        self.assertIn("CYRUS-CVE-2026-47087-61910", ids)
        self.assertIn("CYRUS-ALLOW-PLAINTEXT", ids)
        with open("examples/hardened_imapd.conf", encoding="utf-8") as f:
            self.assertEqual(audit_cyrus(f.read()), [])

    def test_v2_inline_comments_quotes_and_dev_branches(self):
        cfg = """# cyrus_version: 3.11.0
allowplaintext: "1" # comment
tls_versions: tls1 tls1_2
tls_server_cert: disabled
"""
        ids = {x["rule_id"] for x in audit_cyrus(cfg)}
        self.assertIn("CYRUS-CVE-2026-47087-61910", ids)
        self.assertIn("CYRUS-ALLOW-PLAINTEXT", ids)
        self.assertIn("CYRUS-WEAK-TLS", ids)
        self.assertIn("CYRUS-MISSING-TLS-CERT", ids)
        # Last-wins & inline comment non-FP
        ok = """# cyrus_version: 3.12.4
allowplaintext: 1
allowplaintext: 0
httpmodules: caldav # jmap disabled
tls_server_cert: /etc/ssl/imap.crt
"""
        self.assertEqual(audit_cyrus(ok), [])


if __name__ == "__main__":
    unittest.main()
