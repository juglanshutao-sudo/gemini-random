import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ts_codec import INT64_MAX, INT64_MIN, decode_series, encode_series


class TestTSCodec(unittest.TestCase):
    def test_regular_timestamps_high_compression(self):
        series = [1700000000 + 60 * i for i in range(1000)]
        blob = encode_series(series)
        self.assertLess(len(blob), 40)
        self.assertEqual(decode_series(blob), series)

    def test_r5_extreme_int64_and_guards(self):
        extremes = [INT64_MIN, INT64_MAX, INT64_MIN, 0, INT64_MAX]
        blob = encode_series(extremes)
        self.assertEqual(decode_series(blob), extremes)
        with self.assertRaises(ValueError):
            decode_series(blob, max_count=2)
        with self.assertRaises(TypeError):
            encode_series([True, 1, 2])


if __name__ == "__main__":
    unittest.main()
