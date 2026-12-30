import hashlib
import hmac
import unittest
from src.crypto_primitives import (
    sha256, sha256_trace, hmac_sha256, hkdf_extract, hkdf_expand, hkdf_sha256,
    constant_time_compare, avalanche_report
)


class TestCryptoPrimitivesV2(unittest.TestCase):
    def test_sha256_padding_boundaries(self):
        for n in (0, 1, 3, 55, 56, 63, 64, 65, 128, 1000):
            msg = b"a" * n
            self.assertEqual(sha256(msg), hashlib.sha256(msg).digest())

    def test_hmac_rfc4231_tc1_and_long_key_tc6(self):
        # TC1
        key1 = bytes.fromhex("0b" * 20)
        self.assertEqual(hmac_sha256(key1, b"Hi There"), hmac.new(key1, b"Hi There", hashlib.sha256).digest())
        # TC6 (131-byte key > 64-byte block size)
        key6 = bytes.fromhex("aa" * 131)
        data6 = b"Test Using Larger Than Block-Size Key - Hash Key First"
        exp6 = bytes.fromhex("60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54")
        self.assertEqual(hmac_sha256(key6, data6), exp6)

    def test_hkdf_rfc5869_tc1_tc2_tc3_and_bounds(self):
        # TC1
        ikm1 = bytes.fromhex("0b" * 22)
        salt1 = bytes.fromhex("000102030405060708090a0b0c")
        info1 = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9")
        okm1 = bytes.fromhex("3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865")
        self.assertTrue(constant_time_compare(hkdf_sha256(ikm1, 42, salt1, info1), okm1))

        # TC2 (80-byte IKM, salt, info -> 82-byte OKM across 3 blocks)
        ikm2 = bytes(range(0x00, 0x50))
        salt2 = bytes(range(0x60, 0xB0))
        info2 = bytes(range(0xB0, 0x100))
        prk2_exp = bytes.fromhex("06a6b88c5853361a06104c9ceb35b45cef760014904671014a193f40c15fc244")
        okm2_exp = bytes.fromhex(
            "b11e398dc80327a1c8e7f78c596a49344f012eda2d4efad8a050cc4c19afa97c"
            "59045a99cac7827271cb41c65e590e09da3275600c2f09b8367793a9aca3db71"
            "cc30c58179ec3e87c14c01d5c1f3434f1d87"
        )
        prk2 = hkdf_extract(salt2, ikm2)
        self.assertTrue(constant_time_compare(prk2, prk2_exp))
        self.assertTrue(constant_time_compare(hkdf_expand(prk2, info2, 82), okm2_exp))

        # TC3
        okm3 = bytes.fromhex("8da4e775a563c18f715f802a063c5a31b8a11f5c5ee1879ec3454e5f3c738d2d9d201395faa4b61a96c8")
        self.assertTrue(constant_time_compare(hkdf_sha256(ikm1, 42, b"", b""), okm3))

        # Bounds
        self.assertEqual(hkdf_expand(prk2, b"", 0), b"")
        with self.assertRaises(ValueError):
            hkdf_expand(prk2, b"", -1)
        with self.assertRaises(ValueError):
            hkdf_expand(prk2, b"", 8161)

    def test_trace_and_avalanche(self):
        dig, tr = sha256_trace(b"abc")
        self.assertEqual(len(tr), 64)
        self.assertEqual(dig, hashlib.sha256(b"abc").digest())
        av = avalanche_report(b"hello world!")
        self.assertGreater(av["mean_flipped_bits"], 100.0)
        self.assertLess(av["mean_flipped_bits"], 156.0)
        self.assertFalse(constant_time_compare(b"abc", b"ab"))


if __name__ == "__main__":
    unittest.main()
