import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from oscillators import simulate_duffing, simulate_vanderpol, duffing_energy


class TestOscillators(unittest.TestCase):
    def test_vanderpol_limit_cycle_amplitude(self):
        # Classic Van der Pol limit cycle has amplitude ~2.0 independent of initial condition
        r1 = simulate_vanderpol(mu=1.5, y0=(0.1, 0.0), dt=0.01, steps=5000)
        r2 = simulate_vanderpol(mu=1.5, y0=(3.5, 0.0), dt=0.01, steps=5000)
        self.assertAlmostEqual(r1["limit_cycle_amp"], 2.0, delta=0.1)
        self.assertAlmostEqual(r2["limit_cycle_amp"], 2.0, delta=0.1)

    def test_undamped_unforced_duffing_energy_conserved(self):
        res = simulate_duffing(delta=0.0, alpha=-1.0, beta=1.0, gamma=0.0, omega=1.0, y0=(1.2, 0.3), dt=0.005, steps=2000)
        e0 = duffing_energy(res["trajectory"][0][1], res["trajectory"][0][2], -1.0, 1.0)
        e1 = duffing_energy(res["trajectory"][-1][1], res["trajectory"][-1][2], -1.0, 1.0)
        self.assertAlmostEqual(e0, e1, places=5)

    def test_poincare_samples_nonempty(self):
        res = simulate_duffing(steps=3000)
        self.assertGreater(len(res["poincare"]), 3)


if __name__ == "__main__":
    unittest.main()
