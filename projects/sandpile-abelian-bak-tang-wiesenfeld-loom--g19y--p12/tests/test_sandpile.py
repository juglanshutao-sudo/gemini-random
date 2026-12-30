import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sandpile import identity_element, stabilize


class TestSandpile(unittest.TestCase):
    def test_abelian_commutativity_and_identity(self):
        rng = np.random.default_rng(12)
        A = rng.integers(0, 6, size=(9, 9))
        B = rng.integers(0, 6, size=(9, 9))
        s_ab, _ = stabilize(stabilize(A)[0] + B)
        s_ba, _ = stabilize(stabilize(B)[0] + A)
        np.testing.assert_array_equal(s_ab, s_ba)
        e = identity_element(7)
        e2, _ = stabilize(e + e)
        np.testing.assert_array_equal(e, e2)


if __name__ == "__main__":
    unittest.main()
