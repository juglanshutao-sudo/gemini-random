import random
import unittest
from src.pathfinding_algos import standard_bfs, bidir_bfs, astar_manhattan, bidir_astar_manhattan


class TestPathfindingAlgos(unittest.TestCase):
    def test_open_grid(self):
        grid = [[0] * 15 for _ in range(15)]
        for fn in (standard_bfs, bidir_bfs, astar_manhattan, bidir_astar_manhattan):
            d, _ = fn(grid, (0, 0), (14, 14))
            self.assertEqual(d, 28)

    def test_unreachable(self):
        grid = [[0] * 10 for _ in range(10)]
        for r in range(10):
            grid[r][5] = 1
        for fn in (standard_bfs, bidir_bfs, astar_manhattan, bidir_astar_manhattan):
            d, _ = fn(grid, (0, 0), (9, 9))
            self.assertEqual(d, -1)

    def test_random_obstacles_exact_agreement(self):
        rng = random.Random(5040)
        for _ in range(20):
            n = 24
            grid = [[1 if rng.random() < 0.25 else 0 for _ in range(n)] for _ in range(n)]
            grid[0][0] = grid[n - 1][n - 1] = 0
            ref, _ = standard_bfs(grid, (0, 0), (n - 1, n - 1))
            self.assertEqual(bidir_bfs(grid, (0, 0), (n - 1, n - 1))[0], ref)
            self.assertEqual(astar_manhattan(grid, (0, 0), (n - 1, n - 1))[0], ref)
            self.assertEqual(bidir_astar_manhattan(grid, (0, 0), (n - 1, n - 1))[0], ref)


    def test_v2_ragged_grid_and_open_grid_astar_efficiency(self):
        with self.assertRaises(ValueError):
            standard_bfs([[0, 0, 0], [0]], (0, 0), (0, 2))
        grid = [[0] * 40 for _ in range(40)]
        d, exp = astar_manhattan(grid, (0, 0), (39, 39))
        self.assertEqual(d, 78)
        self.assertLess(exp, 200)


if __name__ == "__main__":
    unittest.main()
