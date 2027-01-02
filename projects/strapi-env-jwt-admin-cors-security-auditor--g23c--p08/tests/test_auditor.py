import unittest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_strapi_env, to_sarif, RULES

class TestStrapiV2(unittest.TestCase):
    def test_app_keys_per_key_bypass_caught(self):
        bad = "APP_KEYS=a,b,c,d,e,f,g,h,i\nDATABASE_SSL=no\n"
        ids = {f["rule_id"] for f in audit_strapi_env(bad)}
        self.assertIn("STR-APPKEYS-001", ids)
        self.assertIn("STR-DB-001", ids)
        self.assertIn("STR-SECRET-001", ids)

    def test_hardened_clean_and_sarif(self):
        s1 = "K9x!mP2#qR8vL4nW7zB5cT1yF6hJ3dG0"
        s2 = "M4n$tW8@pL3vK9xR2bQ7zF1yH5jC6dE0"
        good = (
            f"APP_KEYS={s1},{s2}\n"
            f"API_TOKEN_SALT={s1}\nADMIN_JWT_SECRET={s2}\n"
            f"JWT_SECRET={s1}\nTRANSFER_TOKEN_SALT={s2}\n"
            "NODE_ENV=production\nDATABASE_SSL=true\n"
        )
        self.assertEqual(audit_strapi_env(good), [])
        sarif = to_sarif([], "strapi-security-auditor", ".env", RULES)
        self.assertEqual(len(sarif["runs"][0]["tool"]["driver"]["rules"]), len(RULES))

if __name__ == "__main__":
    unittest.main()
