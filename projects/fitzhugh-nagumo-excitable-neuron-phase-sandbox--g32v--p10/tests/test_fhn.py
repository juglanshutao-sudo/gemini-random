import unittest
import numpy as np
from src.fhn_engine import FHNParams, rk4_integrate, find_equilibria, count_spikes


class TestFHN(unittest.TestCase):
    def test_hopf_oscillation_vs_resting_and_pulse(self):
        rest = FHNParams(a=0.7, b=0.8, eps=0.08, i_ext=0.0)
        eq_rest = find_equilibria(rest)
        self.assertEqual(len(eq_rest), 1)
        self.assertTrue(eq_rest[0]["kind"].startswith("stable"))
        _, vs_pulse, _ = rk4_integrate(eq_rest[0]["v"], eq_rest[0]["w"], rest, dt=0.05, steps=1500, pulse_window=(10.0, 16.0, 0.9))
        self.assertGreaterEqual(count_spikes(vs_pulse), 1)

        tonic = FHNParams(a=0.7, b=0.8, eps=0.08, i_ext=0.55)
        self.assertTrue(find_equilibria(tonic)[0]["kind"].startswith("unstable"))
        _, vs, _ = rk4_integrate(-1.0, -0.5, tonic, dt=0.05, steps=3000)
        self.assertGreaterEqual(count_spikes(vs), 3)

    def test_validation_and_hysteresis_and_b_zero(self):
        with self.assertRaises(ValueError):
            rk4_integrate(0, 0, FHNParams(), dt=0.0, steps=10)
        eq0 = find_equilibria(FHNParams(a=0.5, b=0.0, eps=0.08, i_ext=0.0))
        self.assertEqual(len(eq0), 1)
        ringing = np.array([0.0, 0.6, 0.45, 0.55, -0.2, 0.6])
        self.assertEqual(count_spikes(ringing, v_high=0.5, v_low=0.0), 2)


if __name__ == "__main__":
    unittest.main()
