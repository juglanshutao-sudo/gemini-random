import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from consistent_hash import VirtualNodeRing, MaglevHash, jump_consistent_hash, evaluate_hashers


class TestConsistentHashV2(unittest.TestCase):
    def test_evaluate_hashers_balance_and_churn(self):
        res = evaluate_hashers(n_backends=8, n_keys=10000)
        self.assertLess(res["Maglev(65537)"]["load_cv"], 0.05)
        self.assertLess(res["JumpConsistentHash"]["load_cv"], 0.05)
        self.assertLess(res["VirtualNodeRing(100)"]["churn_rate"], 0.20)

    def test_maglev_rejects_composite_table_size(self):
        with self.assertRaises(ValueError):
            MaglevHash(["a", "b"], table_size=100)
        with self.assertRaises(ValueError):
            MaglevHash(["a", "b"], table_size=1)

    def test_ring_vnodes_and_jump_guards(self):
        with self.assertRaises(ValueError):
            VirtualNodeRing(["a"], vnodes=0)
        with self.assertRaises(ValueError):
            jump_consistent_hash("k", 0)


if __name__ == "__main__":
    unittest.main()
