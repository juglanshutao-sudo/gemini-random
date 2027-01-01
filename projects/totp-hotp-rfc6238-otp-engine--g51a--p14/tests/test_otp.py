import unittest
from src.otp_engine import hotp, totp, verify_totp, build_otpauth_uri


class TestOTPRFCVectors(unittest.TestCase):
    def test_rfc4226_hotp_vectors(self):
        # Official RFC 4226 Appendix D test vectors
        key = b"12345678901234567890"
        expected = [
            "755224", "287082", "359152", "969429", "338314",
            "254676", "287922", "162583", "399871", "520489",
        ]
        for c, exp in enumerate(expected):
            self.assertEqual(hotp(key, c, digits=6, algo="SHA1"), exp)

    def test_rfc6238_totp_vectors(self):
        # Official RFC 6238 Appendix B test vectors (8 digits, T=30s)
        key1 = b"12345678901234567890"
        key256 = b"12345678901234567890123456789012"
        key512 = b"1234567890123456789012345678901234567890123456789012345678901234"
        self.assertEqual(totp(key1, 59, digits=8, algo="SHA1"), "94287082")
        self.assertEqual(totp(key256, 59, digits=8, algo="SHA256"), "46119246")
        self.assertEqual(totp(key512, 59, digits=8, algo="SHA512"), "90693936")
        self.assertEqual(totp(key1, 1111111109, digits=8, algo="SHA1"), "07081804")
        self.assertTrue(verify_totp(key1, "94287082", timestamp=89, window=1, digits=8, algo="SHA1"))
        uri = build_otpauth_uri("totp", "Alice:alice@example.com", key1, issuer="Alice")
        self.assertTrue(uri.startswith("otpauth://totp/"))


if __name__ == "__main__":
    unittest.main()
