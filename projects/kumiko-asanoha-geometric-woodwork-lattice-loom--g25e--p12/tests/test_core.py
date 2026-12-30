import unittest
from src.core import build_cut_list, export_svg, generate_kumiko_lattice


class TestKumikoLoom(unittest.TestCase):
    def test_asanoha_generation_and_bom(self):
        strips = generate_kumiko_lattice("asanoha", cols=3, rows=2, side_mm=60.0)
        self.assertGreater(len(strips), 40)
        self.assertTrue(all(s.length > 0 for s in strips))
        bom = build_cut_list(strips)
        roles = {item["role"] for item in bom}
        self.assertIn("asanoha_spoke", roles)
        self.assertIn("asanoha_hinge", roles)
        self.assertIn("jigumi_frame", roles)

    def test_goma_and_sakura_patterns(self):
        for pat in ("goma", "sakura"):
            strips = generate_kumiko_lattice(pat, cols=2, rows=2, side_mm=50.0)
            self.assertGreater(len(strips), 15)
            svg = export_svg(strips)
            self.assertTrue(svg.startswith("<svg"))
            self.assertIn("<line ", svg)

    def test_invalid_pattern_raises(self):
        with self.assertRaises(ValueError):
            generate_kumiko_lattice("unknown_pattern")


if __name__ == "__main__":
    unittest.main()
