import random
import unittest
from src.mastermind_engine import score_guess, KnuthMastermindSolver


class TestMastermindKnuth(unittest.TestCase):
    def test_feedback_scoring(self):
        self.assertEqual(score_guess((0, 1, 2, 3), (0, 1, 3, 2)), (2, 2))
        self.assertEqual(score_guess((0, 0, 1, 1), (1, 1, 0, 0)), (0, 4))
        self.assertEqual(score_guess((0, 0, 1, 2), (0, 0, 0, 0)), (2, 0))

    def test_knuth_guarantees_5_guesses(self):
        rng = random.Random(123)
        for _ in range(12):
            secret = tuple(rng.randrange(6) for _ in range(4))
            solver = KnuthMastermindSolver(6, 4)
            hist = solver.solve(secret)
            self.assertLessEqual(len(hist), 5)
            self.assertEqual(hist[-1][0], secret)


if __name__ == "__main__":
    unittest.main()
