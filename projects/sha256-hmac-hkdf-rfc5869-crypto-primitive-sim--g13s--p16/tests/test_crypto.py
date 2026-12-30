import hashlib
import hmac
import unittest
from src.crypto_primitives import sha256, hmac_sha256, hkdf_extract, hkdf_expand, hkdf_sha256, constant_time_compare


class TestCryptoPrimitives(unittest.TestCase):
    def test_sha256_fips_180_4_vectors(self):
        for msg in (b"", b"abc", b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", b"a" * 1000):
            self.assertEqual(sha256(msg), hashlib.sha256(msg).digest())

    def test_hmac_rfc4231_tc1(self):
        key = bytes.fromhex("0b" * 20)
        data = b"Hi There"
        expected = bytes.fromhex("b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7")
        self.assertEqual(hmac_sha256(key, data), expected)
        self.assertEqual(hmac_sha256(key, data), hmac.new(key, data, hashlib.sha256).digest())

    def test_hkdf_rfc5869_tc1_and_tc3(self):
        # RFC 5869 Test Case 1
        ikm = bytes.fromhex("0b" * 22)
        salt = bytes.fromhex("000102030405060708090a0b0c")
        info = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9")
        prk_exp = bytes.fromhex("077709362c2e32df0ddc3f0dc47bba6390b6c73bb50f9c3122ec844ad7c2b3e5")
        okm_exp = bytes.fromhex("3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865")
        prk = hkdf_extract(salt, ikm)
        self.assertTrue(constant_time_compare(prk, prk_exp))
        self.assertTrue(constant_time_compare(hkdf_expand(prk, info, 42), okm_exp))

        # RFC 5869 Test Case 3 (zero-length salt & info)
        okm3_exp = bytes.fromhex("8da4e775a563c18f715f802a063c5a31b8a11f5c5ee1879ec3454e5f3c738d2d9d201395faa4b61a96c8")
        self.assertTrue(constant_time_compare(hkdf_sha256(ikm, 42, b"", b""), okm3_exp))


if __name__ == "__main__":
    unittest.main()
