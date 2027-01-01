import unittest
from src.auditor import audit_dropbear


class TestDropbearAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        with open("examples/insecure_dropbear.conf", encoding="utf-8") as f:
            ids = {x["rule_id"] for x in audit_dropbear(f.read())}
        self.assertIn("DROPBEAR-CVE-2026-146431-159628", ids)
        self.assertIn("DROPBEAR-REMOTE-PORT-FWD", ids)
        with open("examples/hardened_dropbear.conf", encoding="utf-8") as f:
            self.assertEqual(audit_dropbear(f.read()), [])

    def test_v2_bundled_flags_quotes_and_comment_non_fp(self):
        cfg = """DROPBEAR_EXTRA_ARGS="-sa -p 22"
PasswordAuth="yes"
"""
        ids = {x["rule_id"] for x in audit_dropbear(cfg)}
        self.assertIn("DROPBEAR-REMOTE-PORT-FWD", ids)
        self.assertIn("DROPBEAR-WILDCARD-LISTEN", ids)
        self.assertIn("DROPBEAR-PASSWORD-AUTH", ids)
        ok = """# dropbear_version: 2026.95
DROPBEAR_BANNER="/etc/banner-no-ecdsa.txt"
DROPBEAR_EXTRA_ARGS="-s -w -p 10.0.0.5:22 -r /etc/dropbear/dropbear_ed25519_host_key" # removed -a ecdsa
"""
        self.assertEqual(audit_dropbear(ok), [])


if __name__ == "__main__":
    unittest.main()
