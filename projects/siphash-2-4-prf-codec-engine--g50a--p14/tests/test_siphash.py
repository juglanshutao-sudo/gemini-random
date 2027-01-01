import unittest
from src.siphash_engine import siphash, siphash24_u64, siphash13_u64


class TestSipHash(unittest.TestCase):
    def test_official_aumasson_bernstein_vectors(self):
        # Official SipHash-2-4 test vectors (key = 00 01 ... 0f, msg = 00..len-1)
        key = bytes(range(16))
        expected = {
            0: bytes.fromhex("310e0edd47db6f72"),
            1: bytes.fromhex("fd67dc93c539f874"),
            2: bytes.fromhex("5a4fa9d909806c0d"),
            3: bytes.fromhex("2d7efbd796666785"),
            4: bytes.fromhex("b7877127e09427cf"),
            15: bytes.fromhex("e545be4961ca29a1"),
        }
        for length, exp in expected.items():
            self.assertEqual(siphash(key, bytes(range(length)), 2, 4, 64), exp)

    def test_siphash13_and_128bit(self):
        key = bytes(range(16))
        h128 = siphash(key, bytes(range(15)), 2, 4, 128)
        self.assertEqual(len(h128), 16)
        self.assertNotEqual(siphash13_u64(key, b"hello"), siphash24_u64(key, b"hello"))

    def test_key_validation(self):
        with self.assertRaises(ValueError):
            siphash(b"short", b"msg")


    def test_v2_official_13_and_128_vectors_and_bool_reject(self):
        key = bytes(range(16))
        self.assertEqual(siphash(key, b"", 1, 3, 64), bytes.fromhex("dcc40f055801acab"))
        self.assertEqual(siphash(key, b"", 2, 4, 128), bytes.fromhex("a3817f04ba25a8e66df67214c7550293"))
        with self.assertRaises(ValueError):
            siphash(key, b"x", True, 4, 64)


if __name__ == "__main__":
    unittest.main()
