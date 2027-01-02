import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from matrix_profile_lab import matrix_profile_naive, matrix_profile_stomp, generate_synthetic_ecg_with_motif_and_discord


class TestMatrixProfileLab(unittest.TestCase):
    def test_stomp_matches_naive_numerically(self):
        ts, _, _, _ = generate_synthetic_ecg_with_motif_and_discord(220, 24, seed=11)
        mp_n, _ = matrix_profile_naive(ts, 24)
        mp_s, _ = matrix_profile_stomp(ts, 24)
        self.assertLess(float(np.max(np.abs(mp_n - mp_s))), 1e-4)

    def test_motif_and_discord_localization(self):
        ts, m1, m2, disc = generate_synthetic_ecg_with_motif_and_discord(400, 32, seed=42)
        mp, _ = matrix_profile_stomp(ts, 32)
        best_motif = int(np.argmin(mp))
        best_discord = int(np.argmax(mp))
        self.assertLessEqual(min(abs(best_motif - m1), abs(best_motif - m2)), 3)
        self.assertLessEqual(abs(best_discord - disc), 16)


if __name__ == "__main__":
    unittest.main()
