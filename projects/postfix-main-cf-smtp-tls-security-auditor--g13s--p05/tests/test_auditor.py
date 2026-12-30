import textwrap
import unittest
from src.auditor import audit_main_cf, to_sarif


class TestPostfixAuditor(unittest.TestCase):
    def test_insecure_main_cf(self):
        cfg = textwrap.dedent("""\
            mynetworks = 0.0.0.0/0
            smtpd_relay_restrictions = permit_mynetworks
            smtpd_tls_security_level = none
            smtp_tls_security_level = none
            smtpd_tls_protocols = SSLv3, TLSv1
            smtpd_tls_ciphers = export
            smtpd_sasl_auth_enable = yes
            smtpd_tls_auth_only = no
            disable_vrfy_command = no
            smtpd_helo_required = no
        """)
        findings = audit_main_cf(cfg)
        ids = {f.rule_id for f in findings}
        for expected in ("PFX-001", "PFX-002", "PFX-003", "PFX-004", "PFX-005", "PFX-006", "PFX-007", "PFX-008", "PFX-009"):
            self.assertIn(expected, ids)
        sarif = to_sarif(findings)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 9)

    def test_hardened_main_cf(self):
        cfg = textwrap.dedent("""\
            mynetworks = 127.0.0.0/8 [::1]/128
            smtpd_relay_restrictions = permit_mynetworks,
                permit_sasl_authenticated,
                reject_unauth_destination
            smtpd_tls_security_level = may
            smtp_tls_security_level = dane
            smtpd_tls_protocols = >=TLSv1.2
            smtpd_tls_ciphers = high
            smtpd_sasl_auth_enable = yes
            smtpd_tls_auth_only = yes
            disable_vrfy_command = yes
            smtpd_helo_required = yes
        """)
        findings = audit_main_cf(cfg)
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
