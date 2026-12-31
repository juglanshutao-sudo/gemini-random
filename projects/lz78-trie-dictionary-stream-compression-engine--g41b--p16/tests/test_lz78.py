import unittest
from src.lz78 import compress, decompress


class TestLZ78(unittest.TestCase):
    def test_roundtrip_and_compression(self):
        sample = b"abracadabra abracadabra " * 15
        blob = compress(sample)
        self.assertLess(len(blob), len(sample))
        self.assertEqual(decompress(blob), sample)
        self.assertEqual(decompress(compress(b"")), b"")


if __name__ == "__main__":
    unittest.main()
