import textwrap
import unittest
from src.auditor import audit_main_cf, to_sarif, main


class TestPostfixAuditorV2(unittest.TestCase):
    def test_bypass_regressions_and_master_cf(self):
        cfg = textwrap.dedent("""            mynetworks_style = subnet
            smtpd_relay_restrictions = reject_unknown_helo_hostname, permit_mynetworks
            smtpd_recipient_restrictions = permit, reject_unauth_destination
            smtpd_tls_security_level = may
            smtp_tls_security_level = dane
            smtpd_tls_protocols = >=TLSv1.1
            smtp_tls_mandatory_ciphers = export
            disable_vrfy_command = yes
            smtpd_helo_required = yes
        """)
        master = textwrap.dedent("""            submission inet n - y - - smtpd
              -o smtpd_tls_security_level=none
              -o smtpd_relay_restrictions=permit,reject_unauth_destination
        """)
        findings = audit_main_cf(cfg, master_cf_text=master)
        ids = {f.rule_id for f in findings}
        for r in ("PFX-001", "PFX-002", "PFX-003", "PFX-005", "PFX-006", "PFX-010"):
            self.assertIn(r, ids)
        self.assertEqual(to_sarif(findings)["version"], "2.1.0")

    def test_hardened_main_cf_and_cli_error(self):
        cfg = textwrap.dedent("""            mynetworks = 127.0.0.0/8 [::1]/128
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
        self.assertEqual(audit_main_cf(cfg), [])
        self.assertEqual(main(["/nonexistent/main.cf"]), 2)


if __name__ == "__main__":
    unittest.main()
