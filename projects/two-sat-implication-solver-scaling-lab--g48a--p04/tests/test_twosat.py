import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from twosat_algos import (
    solve_tarjan_scc, solve_kosaraju_scc, solve_papadimitriou, solve_dpll, verify_assignment
)


class TestTwoSAT(unittest.TestCase):
    def test_satisfiable_planted_instance(self):
        rng = random.Random(99)
        n = 40
        planted = [rng.choice([False, True]) for _ in range(n)]
        clauses = []
        for _ in range(80):
            u, v = rng.sample(range(1, n + 1), 2)
            lu = u if planted[u - 1] else -u
            lv = v if rng.random() < 0.5 else -v
            clauses.append((lu, lv))
        for fn in (solve_tarjan_scc, solve_kosaraju_scc, solve_papadimitriou, solve_dpll):
            ans = fn(n, clauses)
            self.assertIsNotNone(ans)
            self.assertTrue(verify_assignment(clauses, ans))

    def test_r1_zero_literal_rejected_and_deep_dpll_iterative(self):
        for fn in (solve_tarjan_scc, solve_kosaraju_scc, solve_papadimitriou, solve_dpll):
            with self.assertRaises(ValueError):
                fn(2, [(0, 1)])
        with self.assertRaises(ValueError):
            verify_assignment([(0, 1)], [False, False])
        # Deep 1200-var instance must not RecursionError in iterative DPLL
        ans = solve_dpll(1200, [(i, -i) for i in range(1, 1201)])
        self.assertIsNotNone(ans)
        # Late unit contradiction must refute instantly via initial unit propagation
        self.assertIsNone(solve_dpll(25, [(25, 25), (-25, -25)]))

    def test_unsatisfiable_contradiction(self):
        clauses = [(1, 2), (-1, 2), (1, -2), (-1, -2)]
        for fn in (solve_tarjan_scc, solve_kosaraju_scc, solve_dpll):
            self.assertIsNone(fn(2, clauses))


if __name__ == "__main__":
    unittest.main()
