import unittest
from src.auditor import audit_clamd


class TestClamAVAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = open("examples/insecure_clamd.conf").read()
        ids = {f["rule_id"] for f in audit_clamd(cfg)}
        self.assertIn("CLAMAV-CVE-2026-20338-20213", ids)
        self.assertIn("CLAMAV-WILDCARD-TCPADDR", ids)
        self.assertIn("CLAMAV-RUN-AS-ROOT", ids)
        self.assertIn("CLAMAV-EXCESSIVE-MAXFILESIZE", ids)

    def test_hardened(self):
        cfg = open("examples/hardened_clamd.conf").read()
        self.assertEqual(audit_clamd(cfg), [])


if __name__ == "__main__":
    unittest.main()
