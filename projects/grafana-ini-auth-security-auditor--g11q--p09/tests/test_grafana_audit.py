import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from grafana_audit import audit_grafana_ini_text


class TestGrafanaAuditV2(unittest.TestCase):
    def test_case_insensitive_sections_inline_comments_and_new_rules(self):
        ini = """
[Server]
protocol = http ; plaintext

[Auth.Anonymous]
enabled = true ; bad
org_role = Admin # critical

[Security]
cookie_secure = true ; comment
cookie_samesite = disabled
secret_key = strong-random-key
admin_password = MyPlaintextPassword123!

[Plugins]
allow_loading_unsigned_plugins = , ,
"""
        rules = {f["rule"] for f in audit_grafana_ini_text(ini)}
        self.assertIn("GRF001", rules)
        self.assertNotIn("GRF002", rules)
        self.assertNotIn("GRF008", rules)
        self.assertIn("GRF009", rules)
        self.assertIn("GRF010", rules)
        self.assertIn("GRF011", rules)

    def test_hardened_grafana_clean(self):
        ini = """
[server]
protocol = https

[security]
cookie_secure = true
cookie_samesite = strict
secret_key = $__file{/run/secrets/grafana_key}
admin_password = $__vault{secret/grafana/admin}

[auth.anonymous]
enabled = false

[users]
allow_sign_up = false
"""
        self.assertEqual(audit_grafana_ini_text(ini), [])


if __name__ == "__main__":
    unittest.main()
