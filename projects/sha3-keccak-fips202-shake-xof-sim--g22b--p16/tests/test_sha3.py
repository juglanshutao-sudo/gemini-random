import unittest, hashlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sha3_fips202 import sha3_224, sha3_256, sha3_384, sha3_512, shake_128, shake_256

class TestSHA3V2(unittest.TestCase):
    def test_fips202_all_variants_and_multiblock_xof(self):
        for msg in (b"", b"abc", b"x" * 200):
            self.assertEqual(sha3_224(msg), hashlib.sha3_224(msg).digest())
            self.assertEqual(sha3_256(msg), hashlib.sha3_256(msg).digest())
            self.assertEqual(sha3_384(msg), hashlib.sha3_384(msg).digest())
            self.assertEqual(sha3_512(msg), hashlib.sha3_512(msg).digest())
        for out_len in (0, 32, 168, 300):
            self.assertEqual(shake_128(b"fips202", out_len), hashlib.shake_128(b"fips202").digest(out_len))
            self.assertEqual(shake_256(b"fips202", out_len), hashlib.shake_256(b"fips202").digest(out_len))
        with self.assertRaises(ValueError):
            shake_128(b"abc", -1)

if __name__ == "__main__":
    unittest.main()
