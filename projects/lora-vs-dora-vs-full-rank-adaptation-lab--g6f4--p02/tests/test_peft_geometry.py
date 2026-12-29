import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from peft_geometry import make_adaptation_task, train_dora, train_full_ft, train_lora


class TestPEFTGeometry(unittest.TestCase):
    def test_low_rank_recovery(self):
        task = make_adaptation_task(d=32, n_train=200, n_test=100, delta_rank=4, seed=42)
        res_lora = train_lora(task, rank=4, steps=200, lr=0.05, seed=0)
        res_dora = train_dora(task, rank=4, steps=200, lr=0.05, seed=0)
        res_full = train_full_ft(task, steps=200, lr=0.05)
        self.assertLess(res_lora["test_mse"], 0.01)
        self.assertLess(res_dora["test_mse"], 0.01)
        self.assertLess(res_full["test_mse"], 0.02)
        self.assertGreater(res_dora["alignment"], 0.85)


if __name__ == "__main__":
    unittest.main()
