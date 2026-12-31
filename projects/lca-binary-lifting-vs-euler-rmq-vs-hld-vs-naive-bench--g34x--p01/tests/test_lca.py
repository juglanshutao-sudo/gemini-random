import unittest
from src.lca_engines import ALL_ENGINES, generate_tree


class TestLCAEngines(unittest.TestCase):
    def test_agreement_across_topologies(self):
        for shape in ("random", "balanced", "skewed", "caterpillar", "chain"):
            parent, children = generate_tree(250, shape, seed=19)
            engines = [cls(parent, children) for cls in ALL_ENGINES]
            for u in range(0, 250, 11):
                for v in range(0, 250, 17):
                    res = {eng.lca(u, v) for eng in engines}
                    self.assertEqual(len(res), 1, f"Disagreement on {shape} ({u},{v}): {res}")

    def test_edge_cases_n1_n2_and_deep_chain(self):
        with self.assertRaises(ValueError):
            generate_tree(0, "random")
        for shape in ("random", "balanced", "skewed", "caterpillar", "chain"):
            p1, c1 = generate_tree(1, shape, seed=1)
            for cls in ALL_ENGINES:
                self.assertEqual(cls(p1, c1).lca(0, 0), 0)
            p2, c2 = generate_tree(2, shape, seed=1)
            for cls in ALL_ENGINES:
                eng = cls(p2, c2)
                self.assertEqual(eng.lca(0, 1), 0)
                self.assertEqual(eng.lca(1, 1), 1)
        p_chain, c_chain = generate_tree(3000, "chain", seed=3)
        for cls in ALL_ENGINES:
            eng = cls(p_chain, c_chain)
            self.assertEqual(eng.lca(2999, 2998), 2998)
            self.assertEqual(eng.lca(2999, 0), 0)


if __name__ == "__main__":
    unittest.main()
