import unittest
from optimizer_lab import bowl_loss_grad, rosenbrock_loss_grad, run_optimizer


class TestOptimizerLab(unittest.TestCase):
    def test_optimizers_reduce_loss_on_rosenbrock_and_bowl(self):
        r_rb = run_optimizer("Adam", rosenbrock_loss_grad, lr=0.05, steps=500, seed=1, noise_std=0.02)
        self.assertLess(r_rb["final_loss"], 0.25)
        r_sgd = run_optimizer("SGD+Momentum", rosenbrock_loss_grad, lr=0.001, steps=500, seed=1, noise_std=0.02)
        self.assertLess(r_sgd["final_loss"], 0.05)
        r_bw = run_optimizer("SGD+Momentum", bowl_loss_grad, lr=0.05, steps=200, seed=1, noise_std=0.01)
        self.assertLess(r_bw["final_loss"], 0.01)


if __name__ == "__main__":
    unittest.main()
