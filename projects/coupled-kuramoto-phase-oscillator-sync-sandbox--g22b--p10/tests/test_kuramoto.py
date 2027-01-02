import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from kuramoto import simulate_kuramoto

class TestKuramotoV2(unittest.TestCase):
    def test_sync_transition_and_guards(self):
        lo = simulate_kuramoto(n=80, K=0.2, steps=300, seed=1)
        hi = simulate_kuramoto(n=80, K=4.0, steps=300, seed=1)
        self.assertGreater(hi["final_r"], lo["final_r"] + 0.35)
        with self.assertRaises(ValueError):
            simulate_kuramoto(n=0)

if __name__ == "__main__":
    unittest.main()
