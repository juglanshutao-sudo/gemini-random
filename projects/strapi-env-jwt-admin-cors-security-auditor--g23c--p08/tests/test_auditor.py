import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_strapi_env
class TestStrapi(unittest.TestCase):
    def test_flags_and_clean(self):
        bad = "APP_KEYS=toBeModified1,toBeModified2\nADMIN_JWT_SECRET=short\nJWT_SECRET=secret\nAPI_TOKEN_SALT=short\nDATABASE_SSL=false\n"
        self.assertEqual({f["id"] for f in audit_strapi_env(bad)}, {"STRAPI-CRYPTO-001", "STRAPI-CRYPTO-002", "STRAPI-CRYPTO-003", "STRAPI-CRYPTO-004", "STRAPI-TLS-001"})
        good = "APP_KEYS=a1b2c3d4e5f60718293a,z9y8x7w6v5u4t3s2r1q0\nADMIN_JWT_SECRET=9f8e7d6c5b4a39281726\nJWT_SECRET=17263544536271809f8e\nAPI_TOKEN_SALT=4a392817263544536271\nDATABASE_SSL=true\n"
        self.assertEqual(len(audit_strapi_env(good)), 0)
if __name__ == "__main__": unittest.main()
