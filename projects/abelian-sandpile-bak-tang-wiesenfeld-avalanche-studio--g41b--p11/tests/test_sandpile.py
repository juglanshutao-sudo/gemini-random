import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from sandpile import AbelianSandpile


class TestSandpile(unittest.TestCase):
    def test_abelian_commutativity_and_stability(self):
        a = AbelianSandpile(9)
        a.drop(4, 4, 25); a.drop(2, 6, 15)
        b = AbelianSandpile(9)
        b.drop(2, 6, 15); b.drop(4, 4, 25)
        self.assertTrue(np.array_equal(a.grid, b.grid))
        self.assertTrue(np.all(a.grid < 4))
        self.assertGreater(a.total_topples, 0)
        self.assertGreater(len(a.avalanche_history), 0)

    def test_size1_boundary_dissipation_and_validation(self):
        s1 = AbelianSandpile(1)
        topples, waves = s1.drop(0, 0, 10)
        self.assertEqual(topples, 2)
        self.assertEqual(int(s1.grid[0, 0]), 2)
        self.assertEqual(waves, 1)
        with self.assertRaises(TypeError):
            s1.drop(True, 0, 1)
        with self.assertRaises(ValueError):
            s1.drop(0, 0, -1)


if __name__ == "__main__":
    unittest.main()
