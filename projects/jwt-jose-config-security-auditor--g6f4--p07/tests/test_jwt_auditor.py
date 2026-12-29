import base64
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from jwt_auditor import audit_jwks, audit_jwt_token


def _b64(obj: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")


class TestJwtAuditor(unittest.TestCase):
    def test_flags_alg_none_jku_kid_and_missing_exp(self):
        tok = f"{_b64({'alg': 'none', 'jku': 'https://evil.example/jwks.json', 'kid': '../../etc/passwd'})}.{_b64({'sub': 'alice'})}."
        ids = {f.rule_id for f in audit_jwt_token(tok)}
        for expected in ("JWT001", "JWT002", "JWT003", "JWT004", "JWT005", "JWT007"):
            self.assertIn(expected, ids)

    def test_flags_private_key_and_weak_rsa_in_jwks(self):
        weak_n = base64.urlsafe_b64encode(b"" * 128).decode().rstrip("=")  # 1024-bit
        jwks = {"keys": [{"kty": "RSA", "kid": "k1", "n": weak_n, "e": "AQAB", "d": "secret"}, {"kty": "oct", "kid": "k1", "k": "abc"}]}
        ids = {f.rule_id for f in audit_jwks(jwks)}
        for expected in ("JWK002", "JWK003", "JWK004", "JWK005"):
            self.assertIn(expected, ids)


if __name__ == "__main__":
    unittest.main()
