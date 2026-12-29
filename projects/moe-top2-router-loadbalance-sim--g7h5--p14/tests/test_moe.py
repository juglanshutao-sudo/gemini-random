import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from moe_router_sim import run_demo

class TestMoE(unittest.TestCase):
    def test_aux_loss_free_reduces_drops(self):
        out = run_demo()
        self.assertLess(out["aux_loss_free_after_25_steps"]["drop_rate"], out["top2_skewed"]["drop_rate"])
        self.assertEqual(out["expert_choice_skewed"]["load_cv"], 0.0)

if __name__ == "__main__":
    unittest.main()
