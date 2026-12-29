import unittest
import csvlint


class TestCSVLint(unittest.TestCase):
    def test_semicolon_ragged_repair_and_type_check(self):
        raw = "id;date;amount\n1;2026-12-30;19.50\n2;2026-12-31\n3;bad_date;42.00;extra\n"
        rep, clean = csvlint.lint_and_repair(raw)
        self.assertEqual(rep["delimiter"], ";")
        self.assertEqual(rep["ragged_rows_repaired"], 2)
        mismatch_cols = {m["column"] for m in rep["type_mismatches"]}
        # Row 3 has 'bad_date' in date and overflow-joined '42.00;extra' in amount
        self.assertEqual(mismatch_cols, {"date", "amount"})
        self.assertIn("2,2026-12-31,", clean)


if __name__ == "__main__":
    unittest.main()
