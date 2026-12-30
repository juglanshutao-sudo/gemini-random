import itertools
import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from linear_crf import LinearChainCRF


class TestLinearCRF(unittest.TestCase):
    def test_log_partition_matches_bruteforce(self):
        rng = np.random.default_rng(0)
        crf = LinearChainCRF(n_labels=3, n_features=4, l2_reg=0.05)
        crf.W = rng.normal(size=(3, 4))
        crf.T = rng.normal(size=(3, 3))
        crf.start = rng.normal(size=3)
        crf.end = rng.normal(size=3)
        X = rng.normal(size=(4, 4))
        log_z, node_m, _ = crf.forward_backward(X)
        scores = [crf.sequence_score(X, np.array(seq)) for seq in itertools.product(range(3), repeat=4)]
        exact_log_z = float(np.log(np.sum(np.exp(scores))))
        self.assertAlmostEqual(log_z, exact_log_z, places=9)
        self.assertTrue(np.allclose(node_m.sum(axis=1), 1.0, atol=1e-9))

    def test_viterbi_matches_bruteforce_argmax(self):
        rng = np.random.default_rng(1)
        crf = LinearChainCRF(n_labels=3, n_features=3)
        crf.W = rng.normal(size=(3, 3))
        crf.T = rng.normal(size=(3, 3))
        crf.start = rng.normal(size=3)
        crf.end = rng.normal(size=3)
        X = rng.normal(size=(5, 3))
        path, score = crf.viterbi(X)
        best = max(
            ((crf.sequence_score(X, np.array(seq)), list(seq)) for seq in itertools.product(range(3), repeat=5)),
            key=lambda z: z[0],
        )
        self.assertEqual(path, best[1])
        self.assertAlmostEqual(score, best[0], places=9)

    def test_analytical_gradient_matches_finite_difference(self):
        rng = np.random.default_rng(2)
        crf = LinearChainCRF(n_labels=2, n_features=3, l2_reg=0.1)
        crf.W = rng.normal(size=(2, 3))
        crf.T = rng.normal(size=(2, 2))
        crf.start = rng.normal(size=2)
        crf.end = rng.normal(size=2)
        ds = [(rng.normal(size=(4, 3)), np.array([0, 1, 1, 0]))]
        _, (gW, gT, gS, gE) = crf.loss_and_grad(ds)
        eps = 1e-6
        for arr, grad in ((crf.W, gW), (crf.T, gT), (crf.start, gS), (crf.end, gE)):
            it = np.nditer(arr, flags=["multi_index"])
            while not it.finished:
                idx = it.multi_index
                orig = arr[idx]
                arr[idx] = orig + eps
                lp, _ = crf.loss_and_grad(ds)
                arr[idx] = orig - eps
                lm, _ = crf.loss_and_grad(ds)
                arr[idx] = orig
                num = (lp - lm) / (2 * eps)
                self.assertAlmostEqual(float(grad[idx]), float(num), places=5)
                it.iternext()


if __name__ == "__main__":
    unittest.main()
