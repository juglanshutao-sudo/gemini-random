import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sandpile import identity_element, stabilize


class TestSandpileV2(unittest.TestCase):
    def test_abelian_identity_and_guards(self):
        rng = np.random.default_rng(12)
        A = rng.integers(0, 6, size=(9, 9))
        B = rng.integers(0, 6, size=(9, 9))
        np.testing.assert_array_equal(stabilize(stabilize(A)[0] + B)[0], stabilize(stabilize(B)[0] + A)[0])
        e = identity_element(7)
        np.testing.assert_array_equal(e, stabilize(e + e)[0])
        with self.assertRaises(ValueError):
            stabilize(np.array([[-1, 4]]))
        with self.assertRaises(RuntimeError):
            stabilize(np.array([[100, 100], [100, 100]]), max_iters=1)


if __name__ == "__main__":
    unittest.main()
