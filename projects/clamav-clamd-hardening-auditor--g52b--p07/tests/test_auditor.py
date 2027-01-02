import unittest
from src.auditor import audit_clamd


class TestClamAVAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        with open("examples/insecure_clamd.conf", encoding="utf-8") as f:
            ids = {x["rule_id"] for x in audit_clamd(f.read())}
        self.assertIn("CLAMAV-CVE-2026-20338-20213", ids)
        with open("examples/hardened_clamd.conf", encoding="utf-8") as f:
            self.assertEqual(audit_clamd(f.read()), [])

    def test_v2_inline_comments_k_units_and_bytes(self):
        cfg = """User root # fix
TCPSocket 3310
TCPAddr 0.0.0.0 # all
MaxFileSize 500000K # ~488MB
"""
        ids = {x["rule_id"] for x in audit_clamd(cfg)}
        self.assertIn("CLAMAV-RUN-AS-ROOT", ids)
        self.assertIn("CLAMAV-WILDCARD-TCPADDR", ids)
        self.assertIn("CLAMAV-EXCESSIVE-MAXFILESIZE", ids)
        self.assertEqual(audit_clamd("User clamav\nMaxFileSize 1024\n"), [])


if __name__ == "__main__":
    unittest.main()
