import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from chord_sim import ChordRing, bounded_load_assign, run_demo


class TestChordSim(unittest.TestCase):
    def test_chord_routing_exact_and_logarithmic(self):
        out = run_demo()
        self.assertLessEqual(out["avg_hops"], 6.0)
        self.assertEqual(out["bounded_load"]["overflows"], 0)
        self.assertLessEqual(out["bounded_load"]["max_load"], out["bounded_load"]["capacity_cap"])


if __name__ == "__main__":
    unittest.main()
