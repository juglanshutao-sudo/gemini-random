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

    def test_unsatisfiable_contradiction(self):
        clauses = [(1, 2), (-1, 2), (1, -2), (-1, -2)]
        for fn in (solve_tarjan_scc, solve_kosaraju_scc, solve_dpll):
            self.assertIsNone(fn(2, clauses))
        self.assertIsNone(solve_papadimitriou(2, clauses, max_steps=50))

    def test_unit_clauses_and_self_loops(self):
        clauses = [(1, 1), (-1, 2), (-2, 3)]
        ans = solve_tarjan_scc(3, clauses)
        self.assertEqual(ans, [True, True, True])
        self.assertEqual(solve_kosaraju_scc(3, clauses), [True, True, True])
        self.assertEqual(solve_dpll(3, clauses), [True, True, True])


if __name__ == "__main__":
    unittest.main()
