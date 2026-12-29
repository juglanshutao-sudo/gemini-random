import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from csv_profiler import profile_csv_bytes


SAMPLE_CSV = (
    b"\xef\xbb\xbfid\tzip\tdate\tscore\n"
    b"1\t01234\t2025-08-01\t10\n"
    b"2\t01235\t2025-08\t11\n"
    b"3\t01236\t2025-08-03\t12\n"
    b"4\t01237\t2025-08-04\t10\n"
    b"5\t01238\t2025-08-05\t11\n"
    b"5\t01239\t2025-08-06\t-999\n"
    b"6\tbroken_row_only_two_cols\n"
)


class TestCSVProfiler(unittest.TestCase):
    def test_detects_bom_tsv_ragged_dup_partial_date_sentinel_outliers(self):
        rep = profile_csv_bytes(SAMPLE_CSV, key_col="id")
        self.assertTrue(rep["has_utf8_bom"])
        self.assertEqual(rep["delimiter"], "\t")
        self.assertEqual(len(rep["ragged_rows"]), 1)
        self.assertEqual(len(rep["duplicate_keys"]), 1)
        cols = {c["name"]: c for c in rep["columns"]}
        self.assertGreater(cols["zip"]["leading_zero_id_count"], 0)
        self.assertEqual(cols["date"]["partial_date_count"], 1)
        self.assertTrue(cols["date"]["mixed_type_anomaly"])
        self.assertEqual(cols["score"]["sentinel_numeric_count"], 1)
        self.assertGreaterEqual(cols["score"]["iqr_outliers"], 1)


if __name__ == "__main__":
    unittest.main()
