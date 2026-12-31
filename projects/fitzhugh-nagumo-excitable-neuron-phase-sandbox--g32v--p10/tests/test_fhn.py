import unittest
from src.fhn_engine import FHNParams, rk4_integrate, find_equilibria, count_spikes


class TestFHN(unittest.TestCase):
    def test_hopf_oscillation_vs_resting(self):
        rest = FHNParams(a=0.7, b=0.8, eps=0.08, i_ext=0.0)
        eq_rest = find_equilibria(rest)
        self.assertEqual(len(eq_rest), 1)
        self.assertTrue(eq_rest[0]["kind"].startswith("stable"))

        tonic = FHNParams(a=0.7, b=0.8, eps=0.08, i_ext=0.55)
        eq_tonic = find_equilibria(tonic)
        self.assertTrue(eq_tonic[0]["kind"].startswith("unstable"))
        _, vs, _ = rk4_integrate(-1.0, -0.5, tonic, dt=0.05, steps=3000)
        self.assertGreaterEqual(count_spikes(vs), 3)


if __name__ == "__main__":
    unittest.main()
