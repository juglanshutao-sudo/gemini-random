import unittest
from src.caustic import caustic_invariants, export_svg


class TestCausticLoom(unittest.TestCase):
    def test_cardioid_and_nephroid_invariants(self):
        c = caustic_invariants(120, 2.0)
        self.assertEqual(c["cusps"], 1)
        self.assertGreater(c["total_chord_length"], 100.0)
        n = caustic_invariants(120, 3.0)
        self.assertEqual(n["cusps"], 2)
        svg = export_svg(60, 2.0)
        self.assertIn("<svg", svg)
        self.assertEqual(svg.count("<line"), 60)


if __name__ == "__main__":
    unittest.main()
