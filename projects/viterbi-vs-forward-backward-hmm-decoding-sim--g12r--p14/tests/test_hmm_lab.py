import unittest
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hmm_lab import viterbi_decode, forward_backward, baum_welch


class TestHMMLab(unittest.TestCase):
    def test_viterbi_forward_backward_and_monotonic_em(self):
        pi = np.array([0.6, 0.4])
        A = np.array([[0.85, 0.15], [0.2, 0.8]])
        B = np.array([[0.9, 0.1], [0.1, 0.9]])
        obs = [0, 0, 0, 0, 1, 1, 1, 1, 0, 0]
        path, lp = viterbi_decode(obs, pi, A, B)
        self.assertEqual(path, [0, 0, 0, 0, 1, 1, 1, 1, 0, 0])
        self.assertLess(lp, 0.0)
        gamma, ll = forward_backward(obs, pi, A, B)
        self.assertTrue(np.allclose(np.sum(gamma, axis=1), 1.0))

        em = baum_welch(obs * 6, n_states=2, n_symbols=2, iters=12, seed=4)
        lls = em["log_likelihoods"]
        for i in range(1, len(lls)):
            self.assertGreaterEqual(lls[i], lls[i - 1] - 1e-6)

    def test_rejects_invalid_probabilities_and_negative_obs(self):
        with self.assertRaises(ValueError):
            viterbi_decode([-1, 0], np.array([0.5, 0.5]), np.array([[0.5, 0.5], [0.5, 0.5]]), np.array([[0.5, 0.5], [0.5, 0.5]]))
        with self.assertRaises(ValueError):
            viterbi_decode([0, 1], np.array([-0.5, 1.5]), np.array([[0.5, 0.5], [0.5, 0.5]]), np.array([[0.5, 0.5], [0.5, 0.5]]))
        with self.assertRaises(ValueError):
            baum_welch([0], n_states=2, n_symbols=2)


if __name__ == "__main__":
    unittest.main()
