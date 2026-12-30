import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_vaultwarden


class TestVaultwardenAuditor(unittest.TestCase):
    def test_v2_bypasses_and_good(self):
        bad = """
SIGNUPS_ALLOWED=true # inline comment
ADMIN_TOKEN='$argon2id$v=19$m=65540,t=3,p=4$'
DOMAIN=http://vault.example.com # comment
SHOW_PASSWORD_HINT=true
SMTP_SECURITY=off # insecure
SMTP_ACCEPT_INVALID_CERTS=true
SMTP_ACCEPT_INVALID_HOSTNAMES=1
ROCKET_ADDRESS=::ffff:0.0.0.0
ROCKET_TLS={}
"""
        ids = {f["rule_id"] for f in audit_vaultwarden(bad)}
        self.assertTrue({"VW-AUTH-001", "VW-ADMIN-001", "VW-TLS-001", "VW-AUTH-002", "VW-SMTP-001", "VW-SMTP-002", "VW-SMTP-003", "VW-NET-001"}.issubset(ids))

        good = """
SIGNUPS_ALLOWED=false # locked down
ADMIN_TOKEN='$$argon2id$$v=19$$m=65540,t=3,p=4$$c2FsdHNhbHQ$$aGFzaGhhc2g'
DOMAIN=https://vault.example.com
SHOW_PASSWORD_HINT=false
SMTP_SECURITY=force_tls
ROCKET_ADDRESS=0.0.0.0
ROCKET_TLS={certs="/ssl/certs.pem",key="/ssl/key.pem"}
"""
        self.assertEqual(audit_vaultwarden(good), [])


if __name__ == "__main__":
    unittest.main()
