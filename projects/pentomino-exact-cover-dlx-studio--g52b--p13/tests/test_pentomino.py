import unittest
from src.pentomino_dlx import solve_pentomino, PENTOMINOES


class TestPentomino(unittest.TestCase):
    def test_6x10_exact_cover(self):
        board = solve_pentomino(6, 10)
        self.assertIsNotNone(board)
        counts = {}
        for row in board:
            for ch in row:
                counts[ch] = counts.get(ch, 0) + 1
        self.assertEqual(set(counts.keys()), set(PENTOMINOES.keys()))
        self.assertTrue(all(v == 5 for v in counts.values()))

    def test_invalid_area(self):
        with self.assertRaises(ValueError):
            solve_pentomino(5, 5)


if __name__ == "__main__":
    unittest.main()
