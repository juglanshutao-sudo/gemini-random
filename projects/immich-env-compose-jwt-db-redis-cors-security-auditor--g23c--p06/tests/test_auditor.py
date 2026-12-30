import unittest, sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_immich_env, to_sarif, main, RULES

class TestImmichV2(unittest.TestCase):
    def test_missing_jwt_and_multi_cidr_proxy(self):
        bad = (
            "DB_PASSWORD=postgres\n"
            "IMMICH_TRUSTED_PROXIES=10.0.0.0/8, ::/0\n"
            "IMMICH_VERSION=release\n"
        )
        ids = {f["rule_id"] for f in audit_immich_env(bad)}
        self.assertIn("IMM-JWT-001", ids)
        self.assertIn("IMM-PROXY-001", ids)
        self.assertIn("IMM-DB-001", ids)
        self.assertIn("IMM-IMG-001", ids)

    def test_hardened_clean_and_cli_exit_zero(self):
        good = (
            "DB_PASSWORD=X9p!2mK7#vQ4rL8nW\n"
            "JWT_SECRET=Z8k!4mP9#qR2vL7nW5cT1yF6hJ3dG0sA8eU2\n"
            "IMMICH_VERSION=v1.132.3\n"
            "IMMICH_TRUSTED_PROXIES=172.18.0.0/16\n"
        )
        self.assertEqual(audit_immich_env(good), [])
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as tf:
            tf.write(good)
            path = tf.name
        try:
            self.assertEqual(main([path, "--format", "sarif", "--fail-on", "medium"]), 0)
        finally:
            os.unlink(path)

if __name__ == "__main__":
    unittest.main()
