import math
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from oscillator_chain import ChainConfig, CoupledOscillatorChain


class TestOscillatorChain(unittest.TestCase):
    def test_analytical_normal_mode_frequencies(self):
        chain = CoupledOscillatorChain(ChainConfig(n_masses=10, stiffness=16.0, mass=1.0))
        for k in range(1, 11):
            self.assertAlmostEqual(
                float(chain.omegas[k - 1]),
                chain.analytical_fixed_omega(k),
                places=10,
            )

    def test_symplectic_energy_conservation_and_mode_purity(self):
        chain = CoupledOscillatorChain(ChainConfig(n_masses=12, stiffness=25.0, dt=0.002))
        chain.excite_normal_mode(2, amplitude=1.0)
        _, _, e0 = chain.energies()
        chain.step(2000)
        _, _, e1 = chain.energies()
        self.assertLess(abs(e1 - e0) / e0, 1e-3)
        me = chain.modal_energies()
        self.assertGreater(float(me[2]) / float(me.sum()), 0.999)

    def test_damping_decays_energy(self):
        chain = CoupledOscillatorChain(ChainConfig(n_masses=8, damping=0.5, dt=0.005))
        chain.pluck_mass(3, amplitude=1.0)
        _, _, e0 = chain.energies()
        chain.step(600)
        _, _, e1 = chain.energies()
        self.assertLess(e1, e0 * 0.5)

    def test_free_boundary_has_zero_translation_mode(self):
        chain = CoupledOscillatorChain(ChainConfig(n_masses=6, boundary="free"))
        self.assertAlmostEqual(float(chain.omegas[0]), 0.0, places=6)


if __name__ == "__main__":
    unittest.main()
