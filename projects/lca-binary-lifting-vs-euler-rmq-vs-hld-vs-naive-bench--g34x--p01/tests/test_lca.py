import unittest
from src.lca_engines import ALL_ENGINES, generate_tree


class TestLCAEngines(unittest.TestCase):
    def test_agreement_across_topologies(self):
        for shape in ("random", "balanced", "skewed", "caterpillar"):
            parent, children = generate_tree(250, shape, seed=19)
            engines = [cls(parent, children) for cls in ALL_ENGINES]
            for u in range(0, 250, 11):
                for v in range(0, 250, 17):
                    res = {eng.lca(u, v) for eng in engines}
                    self.assertEqual(len(res), 1, f"Disagreement on {shape} ({u},{v}): {res}")

    def test_self_and_root(self):
        parent, children = generate_tree(64, "balanced", seed=1)
        for cls in ALL_ENGINES:
            eng = cls(parent, children)
            for u in range(64):
                self.assertEqual(eng.lca(u, u), u)
                self.assertEqual(eng.lca(u, 0), 0)
                self.assertEqual(eng.lca(0, u), 0)


if __name__ == "__main__":
    unittest.main()
