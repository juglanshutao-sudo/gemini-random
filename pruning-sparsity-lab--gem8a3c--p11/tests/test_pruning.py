import unittest
from pruning_lab import make_spirals, TwoLayerMLP, apply_unstructured_magnitude, apply_structured_neuron_pruning

class TestPruningLab(unittest.TestCase):
    def test_mlp_trains_and_prunes_to_exact_sparsity(self):
        X, y = make_spirals(60, 3, seed=1)
        m = TwoLayerMLP(2, 24, 3, seed=2)
        m.train(X, y, epochs=120, lr=0.25)
        self.assertGreater(m.accuracy(X, y), 0.70)
        apply_unstructured_magnitude(m, 0.5)
        zeros = (m.M1 == 0).sum() + (m.M2 == 0).sum()
        total = m.M1.size + m.M2.size
        self.assertAlmostEqual(zeros / total, 0.5, places=1)
        apply_structured_neuron_pruning(m, 0.5)
        self.assertEqual(int((m.M1.sum(axis=0) == 0).sum()), 12)
