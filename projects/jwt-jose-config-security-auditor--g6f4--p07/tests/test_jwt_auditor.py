import base64
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from jwt_auditor import audit_jwks, audit_jwt_token


def _b64(obj) -> str:
    return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")


class TestJwtAuditor(unittest.TestCase):
    def test_v2_guards_bool_exp_x5c_non_dict_and_ec_private_key(self):
        # Non-dict JSON must not crash
        self.assertEqual(audit_jwt_token(f"{_b64([1, 2])}.{_b64({})}.sig")[0].rule_id, "JWT000")
        # Bool exp & x5c
        tok = f"{_b64({'alg': 'RS256', 'x5c': ['cert']})}.{_b64({'exp': True, 'iss': ' ', 'aud': ' '})}.sig"
        ids = {f.rule_id for f in audit_jwt_token(tok)}
        self.assertTrue({"JWT003", "JWT005", "JWT007"}.issubset(ids))
        # EC private key leak + unhashable kid
        jwks = {"keys": [{"kty": "EC", "kid": ["bad"], "d": "priv_d", "x": "a", "y": "b"}]}
        jids = {f.rule_id for f in audit_jwks(jwks)}
        self.assertTrue({"JWK001", "JWK004"}.issubset(jids))


if __name__ == "__main__":
    unittest.main()
