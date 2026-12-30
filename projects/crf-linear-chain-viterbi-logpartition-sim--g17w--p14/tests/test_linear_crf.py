import itertools
import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from linear_crf import LinearChainCRF, logsumexp


class TestLinearCRFV2(unittest.TestCase):
    def test_log_partition_and_viterbi_match_bruteforce(self):
        rng = np.random.default_rng(0)
        crf = LinearChainCRF(n_labels=3, n_features=4, l2_reg=0.05)
        crf.W = rng.normal(size=(3, 4))
        crf.T = rng.normal(size=(3, 3))
        crf.start = rng.normal(size=3)
        crf.end = rng.normal(size=3)
        X = rng.normal(size=(4, 4))
        log_z, node_m, edge_m = crf.forward_backward(X)
        scores = [crf.sequence_score(X, np.array(seq)) for seq in itertools.product(range(3), repeat=4)]
        self.assertAlmostEqual(log_z, float(np.log(np.sum(np.exp(scores)))), places=9)
        self.assertTrue(np.allclose(node_m.sum(axis=1), 1.0, atol=1e-9))
        self.assertTrue(np.allclose(edge_m[0].sum(axis=1), node_m[0], atol=1e-9))
        path, score = crf.viterbi(X)
        best = max(((crf.sequence_score(X, np.array(seq)), list(seq)) for seq in itertools.product(range(3), repeat=4)), key=lambda z: z[0])
        self.assertEqual(path, best[1])

    def test_empty_sequence_and_neginf_logsumexp(self):
        crf = LinearChainCRF(n_labels=2, n_features=3)
        lz, nm, em = crf.forward_backward(np.zeros((0, 3)))
        self.assertEqual(lz, 0.0)
        self.assertEqual(nm.shape, (0, 2))
        self.assertEqual(crf.viterbi(np.zeros((0, 3))), ([], 0.0))
        self.assertTrue(np.isneginf(logsumexp(np.array([-np.inf, -np.inf]))))


if __name__ == "__main__":
    unittest.main()
