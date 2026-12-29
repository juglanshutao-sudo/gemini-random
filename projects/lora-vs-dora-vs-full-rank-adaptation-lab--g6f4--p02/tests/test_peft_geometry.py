import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from peft_geometry import make_adaptation_task, subspace_alignment, train_dora, train_full_ft, train_lora


class TestPEFTGeometry(unittest.TestCase):
    def test_lora_step1_gA_zero_matches_freeze_A(self):
        task = make_adaptation_task(d=16, n_train=60, n_test=40, delta_rank=4, seed=0)
        r_free = train_lora(task, rank=4, steps=1, lr=0.05, seed=0, freeze_A=False)
        r_frz = train_lora(task, rank=4, steps=1, lr=0.05, seed=0, freeze_A=True)
        self.assertAlmostEqual(float(np.linalg.norm(r_free["W"] - r_frz["W"], "fro")), 0.0, places=12)

    def test_zero_update_alignment_is_zero(self):
        task = make_adaptation_task(d=16, delta_rank=4, seed=1)
        self.assertEqual(subspace_alignment(np.zeros((16, 16)), task["Delta_W"], k=4), 0.0)

    def test_low_rank_recovery_and_validation(self):
        task = make_adaptation_task(d=32, n_train=200, n_test=100, delta_rank=4, seed=42)
        res_dora = train_dora(task, rank=4, steps=200, lr=0.05, seed=0)
        res_full = train_full_ft(task, steps=200, lr=0.03)
        self.assertLess(res_dora["test_mse"], 0.01)
        self.assertLess(res_full["test_mse"], 0.01)
        self.assertGreater(res_dora["alignment"], 0.85)
        with self.assertRaises(ValueError):
            train_lora(task, rank=0)


if __name__ == "__main__":
    unittest.main()
