import unittest, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from train_bench import init_mlp, forward_backward_full, eval_weights

class TestBackprop(unittest.TestCase):
    def test_finite_difference_gradient_check(self):
        rng = np.random.default_rng(7)
        X = rng.normal(0, 1, (16, 28))
        y = rng.integers(0, 6, size=16)
        W = init_mlp(7)
        _, _, grads = forward_backward_full(W, X, y)
        eps = 1e-6
        for key in ("W1", "W2", "W3", "b2"):
            idx = (0, 0) if W[key].ndim == 2 else (0,)
            orig = W[key][idx]
            W[key][idx] = orig + eps
            lp, _ = eval_weights(W, X, y)
            W[key][idx] = orig - eps
            lm, _ = eval_weights(W, X, y)
            W[key][idx] = orig
            num_g = (lp - lm) / (2 * eps)
            self.assertAlmostEqual(num_g, grads[key][idx], places=5)

if __name__ == "__main__":
    unittest.main()
