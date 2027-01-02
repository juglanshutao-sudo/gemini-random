import unittest, sys, os, tempfile, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_paperless_env, audit_paperless_compose, to_sarif, main, RULES

class TestPaperlessV2(unittest.TestCase):
    def test_url_localhost_bypass_and_booleans(self):
        bad = (
            "PAPERLESS_SECRET_KEY=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"
            "PAPERLESS_DEBUG=yes\n"
            "PAPERLESS_URL=http://evil.com/?localhost\n"
            "PAPERLESS_ENABLE_HTTP_REMOTE_USER=1\n"
        )
        ids = {f["rule_id"] for f in audit_paperless_env(bad)}
        self.assertIn("PLX-CRYPTO-001", ids)
        self.assertIn("PLX-DEBUG-001", ids)
        self.assertIn("PLX-TLS-001", ids)
        self.assertIn("PLX-AUTH-002", ids)

    def test_hardened_with_hash_in_secret_is_clean(self):
        good = (
            "PAPERLESS_SECRET_KEY=K9x!mP2#qR8vL4nW7zB5cT1yF6hJ3dG0sA8eU2\n"
            "PAPERLESS_DEBUG=false\n"
            "PAPERLESS_URL=https://docs.example.com\n"
        )
        self.assertEqual(audit_paperless_env(good), [])

    def test_compose_and_sarif_cli(self):
        comp = "services:\n  db:\n    ports:\n      - \"5432:5432\"\n    privileged: true\n"
        self.assertEqual(len(audit_paperless_compose(comp)), 2)
        sarif = to_sarif(audit_paperless_env("PAPERLESS_DEBUG=true\n"), "paperless-ngx-auditor", ".env", RULES)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertIn("$schema", sarif)
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as tf:
            tf.write("PAPERLESS_DEBUG=true\n")
            path = tf.name
        try:
            self.assertEqual(main([path, "--format", "sarif", "--fail-on", "high"]), 1)
        finally:
            os.unlink(path)

if __name__ == "__main__":
    unittest.main()
