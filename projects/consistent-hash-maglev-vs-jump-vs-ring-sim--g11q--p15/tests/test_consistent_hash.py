import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from consistent_hash import evaluate_hashers, jump_consistent_hash, MaglevHash


class TestConsistentHash(unittest.TestCase):
    def test_balance_and_minimal_churn(self):
        res = evaluate_hashers(n_backends=16, n_keys=8000)
        # Maglev & Jump should achieve very low load CV (< 0.04) and near-ideal churn (~1/16 = 0.0625)
        self.assertLess(res["Maglev(65537)"]["load_cv"], 0.07)
        self.assertLess(res["JumpConsistentHash"]["load_cv"], 0.07)
        self.assertLess(res["Maglev(65537)"]["churn_rate"], 0.09)
        self.assertLess(res["JumpConsistentHash"]["churn_rate"], 0.09)

    def test_guards(self):
        with self.assertRaises(ValueError):
            jump_consistent_hash("k", 0)
        with self.assertRaises(ValueError):
            MaglevHash([])


if __name__ == "__main__":
    unittest.main()
