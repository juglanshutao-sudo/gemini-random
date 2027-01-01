import unittest
from src.align_algos import sw_gotoh_affine, sw_linear_gap, sw_gotoh_banded, sw_gotoh_xdrop


class TestAlignAlgos(unittest.TestCase):
    def test_exact_match_and_affine_gap(self):
        self.assertEqual(sw_gotoh_affine("ACGTACGT", "ACGTACGT"), 16)
        self.assertEqual(sw_linear_gap("ACGTACGT", "ACGTACGT"), 16)
        self.assertEqual(sw_gotoh_affine("ACGTGGGGACGT", "ACGTACGT"), 9)
        self.assertEqual(sw_gotoh_banded("ACGTGGGGACGT", "ACGTACGT", band=8), 9)
        self.assertEqual(sw_gotoh_xdrop("ACGTGGGGACGT", "ACGTACGT", xdrop=15), 9)

    def test_v2_validation(self):
        self.assertEqual(sw_gotoh_affine("", "ACGT"), 0)
        with self.assertRaises(ValueError):
            sw_gotoh_banded("ACGT", "ACGT", band=-1)
        with self.assertRaises(ValueError):
            sw_linear_gap("AAA", "BBB", gap=1)
        with self.assertRaises(TypeError):
            sw_gotoh_affine("AAA", "BBB", match=True)


if __name__ == "__main__":
    unittest.main()
