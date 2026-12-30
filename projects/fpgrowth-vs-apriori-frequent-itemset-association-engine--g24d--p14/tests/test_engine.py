import unittest
from src.engine import mine_fpgrowth, mine_apriori, generate_association_rules


SAMPLE_TXNS = [
    ["milk", "bread", "butter"],
    ["beer", "bread"],
    ["milk", "bread", "butter", "eggs"],
    ["milk", "bread", "eggs"],
    ["beer", "chips"],
    ["milk", "butter", "eggs"],
    ["bread", "butter", "jam"],
    ["milk", "bread", "butter"],
]


class TestFPGrowthVsApriori(unittest.TestCase):
    def test_fpgrowth_and_apriori_exact_equivalence(self):
        fp = mine_fpgrowth(SAMPLE_TXNS, min_support=0.25)
        ap = mine_apriori(SAMPLE_TXNS, min_support=0.25)
        self.assertEqual(set(fp.keys()), set(ap.keys()))
        for k in fp:
            self.assertAlmostEqual(fp[k], ap[k], places=9)

    def test_association_rules_metrics(self):
        fp = mine_fpgrowth(SAMPLE_TXNS, min_support=0.35)
        rules = generate_association_rules(fp, min_confidence=0.6)
        self.assertTrue(len(rules) > 0)
        for r in rules:
            self.assertGreaterEqual(r.confidence, 0.6 - 1e-9)
            self.assertGreater(r.lift, 0.0)


if __name__ == "__main__":
    unittest.main()
