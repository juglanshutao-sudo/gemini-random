import unittest
from auditor import audit_komodo_toml

class TestKomodoAuditor(unittest.TestCase):
    def test_vulnerable(self):
        cfg = """
        passkey = "changeme"
        jwt_secret = "secret"
        ssl_enabled = false
        allowed_ips = ["0.0.0.0/0"]
        transparent_mode = true
        enable_new_users = true
        disable_confirm_dialog = true
        """
        ids = {f.rule_id for f in audit_komodo_toml(cfg)}
        self.assertEqual(ids, {"KM-001", "KM-002", "KM-003", "KM-004", "KM-005", "KM-006", "KM-007"})

    def test_single_quoted_and_comments(self):
        cfg = """
        # ssl_enabled = false
        passkey = 'xK9#mP2qR7vL4nW8tB3yZ6cF1hJ5'
        jwt_secret = '9f8e7d6c5b4a3210fedcba9876543210aabbccdd'
        ssl_enabled = true
        allowed_ips = ['10.0.10.5']
        transparent_mode = false
        enable_new_users = false
        disable_confirm_dialog = false
        """
        self.assertEqual(audit_komodo_toml(cfg), [])

    def test_malformed(self):
        res = audit_komodo_toml("passkey = [unclosed")
        self.assertEqual(res[0].rule_id, "KM-000")

if __name__ == "__main__":
    unittest.main()
