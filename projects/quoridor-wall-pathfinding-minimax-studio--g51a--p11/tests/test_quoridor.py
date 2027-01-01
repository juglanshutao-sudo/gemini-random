import unittest
from src.quoridor_engine import QuoridorGame


class TestQuoridor(unittest.TestCase):
    def test_moves_walls_and_bfs_legality(self):
        g = QuoridorGame(size=5, walls_per_player=4)
        self.assertEqual(g.shortest_path_len(0), 4)
        g.place_wall("H", 0, 0)
        g.place_wall("H", 0, 2)
        # Blocking the last gap must be rejected by BFS legality check
        self.assertFalse(g.can_place_wall("H", 0, 1))
        act = g.choose_ai_move()
        self.assertIn(act[0], ("M", "W"))

    def test_pawn_jump_over_opponent(self):
        g = QuoridorGame(size=5, walls_per_player=4)
        g.pawns = [(2, 2), (1, 2)]
        self.assertIn((0, 2), g.legal_pawn_moves(0))


if __name__ == "__main__":
    unittest.main()
