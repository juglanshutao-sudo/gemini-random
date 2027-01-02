import unittest
from src.caustic import generate_chords, caustic_invariants, export_svg


class TestCausticV2(unittest.TestCase):
    def test_chords_invariants_and_guards(self):
        self.assertEqual(len(generate_chords(100, 2.0)), 100)
        self.assertEqual(caustic_invariants(2.0)["cusps"], 1.0)
        self.assertEqual(caustic_invariants(0.0)["cusps"], 0.0)
        self.assertIn("<svg", export_svg(40, 3.0))
        with self.assertRaises(ValueError):
            generate_chords(10, 2.0, radius=-5.0)
        with self.assertRaises(ValueError):
            generate_chords(10, float("nan"))


if __name__ == "__main__":
    unittest.main()
