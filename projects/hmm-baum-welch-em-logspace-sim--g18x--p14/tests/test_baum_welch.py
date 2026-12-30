import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from baum_welch import LogSpaceHMM


class TestBaumWelchV2(unittest.TestCase):
    def test_monotone_and_validation(self):
        rng = np.random.default_rng(14)
        seqs = [rng.integers(0, 3, size=25) for _ in range(6)]
        hmm = LogSpaceHMM(2, 3, seed=3)
        hist = hmm.fit(seqs, max_iter=15)
        for i in range(1, len(hist)):
            self.assertGreaterEqual(hist[i], hist[i - 1] - 1e-6)
        with self.assertRaises(ValueError):
            hmm.forward_backward(np.array([-1]))
        with self.assertRaises(ValueError):
            hmm.fit([])
        with self.assertRaises(ValueError):
            LogSpaceHMM(0, 3)


if __name__ == "__main__":
    unittest.main()
