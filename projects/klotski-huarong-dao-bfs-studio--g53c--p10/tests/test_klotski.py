import unittest
from src.klotski import Block, KlotskiBoard


class TestKlotski(unittest.TestCase):
    def test_bfs_shortest_path(self):
        # 3-move solvable mini-Klotski
        b = KlotskiBoard([
            Block("C", 1, 1, 2, 2),
            Block("H", 3, 1, 1, 2),
        ])
        sol = b.solve_bfs()
        self.assertIsNotNone(sol)
        self.assertEqual(len(sol), 6)

    def test_validation(self):
        with self.assertRaises(ValueError):
            KlotskiBoard([Block("S1", 0, 0, 1, 1)])  # missing C
        with self.assertRaises(ValueError):
            KlotskiBoard([Block("C", 0, 1, 2, 2), Block("S", 0, 1, 1, 1)])  # overlap


if __name__ == "__main__":
    unittest.main()
