import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hmm_lab import viterbi_decode, forward_backward, baum_welch


class TestHMMLab(unittest.TestCase):
    def test_viterbi_fb_and_baum_welch_monotonicity(self):
        rng = np.random.default_rng(7)
        pi = np.array([0.5, 0.5])
        A = np.array([[0.93, 0.07], [0.08, 0.92]])
        B = np.array([[0.75, 0.20, 0.05], [0.05, 0.20, 0.75]])
        states, obs = [], []
        s = 0
        for _ in range(250):
            states.append(s)
            obs.append(int(rng.choice(3, p=B[s])))
            s = int(rng.choice(2, p=A[s]))
        vp, _ = viterbi_decode(obs, pi, A, B)
        ll, gamma, _, _ = forward_backward(obs, pi, A, B)
        self.assertGreater(float(np.mean(vp == states)), 0.85)
        self.assertGreater(float(np.mean(np.argmax(gamma, axis=1) == states)), 0.85)
        self.assertTrue(np.isfinite(ll))
        _, _, _, lls = baum_welch(obs, 2, 3, max_iter=20, seed=2)
        for i in range(1, len(lls)):
            self.assertGreaterEqual(lls[i], lls[i - 1] - 1e-6)


if __name__ == "__main__":
    unittest.main()
