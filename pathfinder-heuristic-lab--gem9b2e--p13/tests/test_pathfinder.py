import unittest
from pathfinder_lab import generate_grid, astar, bidirectional_astar


class TestPathfinderLab(unittest.TestCase):
    def test_exact_optimality_across_topologies(self):
        for topo in ("random_obstacles", "bug_trap_rooms", "narrow_corridors"):
            grid, start, goal = generate_grid(topo, size=32, seed=3)
            d = astar(grid, start, goal, weight=0.0)
            a1 = astar(grid, start, goal, weight=1.0)
            bi = bidirectional_astar(grid, start, goal)
            self.assertIsNotNone(d["cost"])
            self.assertEqual(a1["cost"], d["cost"], f"A* mismatch on {topo}")
            self.assertEqual(bi["cost"], d["cost"], f"Bidirectional A* mismatch on {topo}")

    def test_weighted_astar_bounded_suboptimality(self):
        grid, start, goal = generate_grid("bug_trap_rooms", size=40, seed=7)
        d = astar(grid, start, goal, weight=0.0)
        w2 = astar(grid, start, goal, weight=2.0)
        self.assertLessEqual(w2["cost"], 2.0 * d["cost"])
        self.assertGreaterEqual(w2["cost"], d["cost"])


if __name__ == "__main__":
    unittest.main()
