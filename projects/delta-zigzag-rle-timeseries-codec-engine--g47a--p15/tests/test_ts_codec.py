import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ts_codec import decode_series, encode_series


class TestTSCodec(unittest.TestCase):
    def test_regular_timestamps_high_compression(self):
        series = [1700000000 + 60 * i for i in range(1000)]
        blob = encode_series(series)
        self.assertLess(len(blob), 40)  # 8000 raw bytes -> < 40 bytes!
        self.assertEqual(decode_series(blob), series)

    def test_jitter_negative_and_corruption_guard(self):
        series = [100, 95, 90, 120, -50, -50, -50, 0, 1000000]
        blob = encode_series(series)
        self.assertEqual(decode_series(blob), series)
        bad = bytearray(blob)
        bad[-1] ^= 0xFF
        with self.assertRaises(ValueError):
            decode_series(bytes(bad))
        with self.assertRaises(TypeError):
            encode_series([True, 1, 2])


if __name__ == "__main__":
    unittest.main()
