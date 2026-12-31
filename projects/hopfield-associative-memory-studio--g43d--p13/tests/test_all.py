import unittest
import random
from src.core import HopfieldNetwork


class TestHopfield(unittest.TestCase):
    def test_recall_and_monotonic_energy(self):
        rng = random.Random(4313)
        n = 36
        patterns = [[rng.choice((-1, 1)) for _ in range(n)] for _ in range(3)]
        for rule in ("hebbian", "storkey"):
            net = HopfieldNetwork(n, rule=rule)
            net.train(patterns)
            corrupted = list(patterns[0])
            for idx in range(5):
                corrupted[idx] *= -1
            recalled, energies = net.recall(corrupted, max_sweeps=25, seed=7)
            self.assertEqual(recalled, patterns[0], f"{rule} failed to recall pattern")
            for i in range(1, len(energies)):
                self.assertLessEqual(energies[i], energies[i - 1] + 1e-9)

    def test_validation(self):
        with self.assertRaises(ValueError):
            HopfieldNetwork(1)
        with self.assertRaises(ValueError):
            HopfieldNetwork(10, rule="invalid")


    def test_v2_length_and_symmetry(self):
        net = HopfieldNetwork(4, rule="storkey")
        net.train([[1, -1, 1, -1]])
        with self.assertRaises(ValueError):
            net.energy([1, -1])
        with self.assertRaises(ValueError):
            net.recall([1, -1, 1, -1, 1])
        for i in range(4):
            self.assertEqual(net.weights[i][i], 0.0)
            for j in range(4):
                self.assertAlmostEqual(net.weights[i][j], net.weights[j][i], places=12)

if __name__ == "__main__":
    unittest.main()
