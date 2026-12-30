import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_slapd_conf


class TestOpenLDAPAuditor(unittest.TestCase):
    def test_detects_plaintext_rootpw_weak_tls_and_open_acl(self):
        cfg = '''
        rootpw secret123
        TLSProtocolMin 3.1
        access to * by * read
        '''
        ids = {f["rule_id"] for f in audit_slapd_conf(cfg)}
        self.assertIn("LDAP-AUTH-001", ids)
        self.assertIn("LDAP-TLS-001", ids)
        self.assertIn("LDAP-ANON-001", ids)
        self.assertIn("LDAP-ACL-001", ids)

    def test_hardened_slapd_clean(self):
        cfg = '''
        rootpw {ARGON2}$argon2id$v=19$m=65536,t=3,p=4$salt$hash
        disallow bind_anon
        TLSProtocolMin 3.3
        security tls=1 ssf=128
        access to attrs=userPassword by self write by anonymous auth by * none
        '''
        self.assertEqual(audit_slapd_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
