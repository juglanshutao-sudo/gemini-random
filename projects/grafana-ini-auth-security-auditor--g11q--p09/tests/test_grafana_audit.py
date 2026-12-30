import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from grafana_audit import audit_grafana_ini_text


class TestGrafanaAudit(unittest.TestCase):
    def test_insecure_grafana_ini(self):
        ini = """
[auth.anonymous]
enabled = true
org_role = Admin

[security]
cookie_secure = false
allow_embedding = true
secret_key = SW2YcwTIb9zpOOhoPsMm
admin_password = admin

[panels]
disable_sanitize_html = true

[users]
allow_sign_up = true

[plugins]
allow_loading_unsigned_plugins = evil-datasource
"""
        rules = {f["rule"] for f in audit_grafana_ini_text(ini)}
        for r in ("GRF001", "GRF002", "GRF003", "GRF004", "GRF005", "GRF006", "GRF007", "GRF008"):
            self.assertIn(r, rules)

    def test_hardened_grafana_ini(self):
        ini = """
[auth.anonymous]
enabled = false

[security]
cookie_secure = true
allow_embedding = false
secret_key = $__file{/run/secrets/grafana_secret}

[panels]
disable_sanitize_html = false

[users]
allow_sign_up = false
"""
        self.assertEqual(audit_grafana_ini_text(ini), [])


if __name__ == "__main__":
    unittest.main()
