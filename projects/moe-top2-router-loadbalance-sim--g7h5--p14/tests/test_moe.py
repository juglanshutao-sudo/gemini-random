import unittest, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from moe_router_sim import run_demo, simulate_token_choice, simulate_expert_choice, simulate_aux_loss_free

class TestMoE(unittest.TestCase):
    def test_uniform_logits_tie_breaking_and_guards(self):
        u = np.zeros((200, 4))
        res = simulate_token_choice(u, k=2, cap_factor=1.25, seed=1)
        self.assertLess(res["drop_rate"], 0.05)
        self.assertLess(res["load_cv"], 0.2)
        ec = simulate_expert_choice(np.zeros((2, 8)), k=6)
        self.assertEqual(ec["cap"], 2)
        with self.assertRaises(ValueError):
            simulate_aux_loss_free([])

    def test_aux_loss_free_reduces_drops(self):
        out = run_demo()
        self.assertLess(out["aux_loss_free_after_30_steps"]["drop_rate"], out["top2_skewed"]["drop_rate"])
        self.assertEqual(out["expert_choice_skewed"]["load_cv"], 0.0)

if __name__ == "__main__":
    unittest.main()
