import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from csv_profiler import profile_csv_bytes


class TestCSVProfilerV2(unittest.TestCase):
    def test_empty_bom_and_whitespace_do_not_crash(self):
        for payload in (b"", b"\xef\xbb\xbf", b"   \n  "):
            rep = profile_csv_bytes(payload)
            self.assertEqual(rep["error"], "empty file")

    def test_sentinels_excluded_so_real_outliers_visible(self):
        raw = b"score\n10\n11\n12\n10\n11\n10\n999\n-999\n-999\n-999\n"
        rep = profile_csv_bytes(raw)
        col = rep["columns"][0]
        self.assertEqual(col["sentinel_numeric_count"], 3)
        self.assertGreaterEqual(col["iqr_outliers"], 1)


if __name__ == "__main__":
    unittest.main()
