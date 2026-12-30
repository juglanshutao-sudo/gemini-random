import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from catmull_clark import unit_cube_mesh, catmull_clark_step, euler_characteristic


class TestCatmullClark(unittest.TestCase):
    def test_cube_octahedron_and_open_quad(self):
        v, f = unit_cube_mesh()
        self.assertEqual(euler_characteristic(v, f), 2)
        for expected_f in (24, 96, 384):
            v, f = catmull_clark_step(v, f)
            self.assertEqual(len(f), expected_f)
            self.assertTrue(all(len(face) == 4 for face in f))
            self.assertEqual(euler_characteristic(v, f), 2)

        # Open single planar quad -> 4 quads, Euler characteristic = 1, remains planar z=0
        qv = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], dtype=np.float64)
        qf = [[0, 1, 2, 3]]
        qv2, qf2 = catmull_clark_step(qv, qf)
        self.assertEqual(len(qf2), 4)
        self.assertEqual(euler_characteristic(qv2, qf2), 1)
        self.assertTrue(np.allclose(qv2[:, 2], 0.0))

        # Octahedron (8 triangular faces -> 24 quads after 1 step, chi=2)
        ov = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], dtype=np.float64)
        of = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
        ov2, of2 = catmull_clark_step(ov, of)
        self.assertEqual(len(of2), 24)
        self.assertEqual(euler_characteristic(ov2, of2), 2)

        # Validation rejects degenerate face
        with self.assertRaises(ValueError):
            catmull_clark_step(qv, [[0, 0, 1]])


if __name__ == "__main__":
    unittest.main()
