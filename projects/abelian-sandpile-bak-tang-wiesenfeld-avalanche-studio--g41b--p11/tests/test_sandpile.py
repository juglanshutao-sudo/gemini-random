import unittest
import numpy as np
from src.sandpile import AbelianSandpile


class TestSandpile(unittest.TestCase):
    def test_abelian_commutativity(self):
        a = AbelianSandpile(9)
        b = AbelianSandpile(9)
        a.drop(4, 4, 30); a.drop(2, 3, 25)
        b.drop(2, 3, 25); b.drop(4, 4, 30)
        np.testing.assert_array_equal(a.grid, b.grid)
        self.assertTrue(a.is_stable())


if __name__ == "__main__":
    unittest.main()
