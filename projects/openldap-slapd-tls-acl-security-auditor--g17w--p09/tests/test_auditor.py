import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_slapd_conf


class TestOpenLDAPAuditorV2(unittest.TestCase):
    def test_red_team_multiline_acl_smd5_bind_anon_dn_and_quoted_tls(self):
        cfg = """
        TLSProtocolMin "3.1"
        disallow bind_anon_dn
        rootpw {SMD5}fakehash
        access to *
            by anonymous manage
        """
        ids = {f["rule_id"] for f in audit_slapd_conf(cfg)}
        self.assertEqual(
            ids,
            {"LDAP-AUTH-001", "LDAP-TLS-001", "LDAP-TLS-002", "LDAP-ACL-001", "LDAP-ANON-001"},
        )

    def test_hardened_slapd_clean(self):
        cfg = """
        TLSProtocolMin 3.3
        security ssf=256
        disallow bind_anon
        rootpw {ARGON2}$argon2id$v=19$m=65536,t=3,p=4$salt$hash
        access to attrs=userPassword
            by self write
            by anonymous auth
            by * none
        """
        self.assertEqual(audit_slapd_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
