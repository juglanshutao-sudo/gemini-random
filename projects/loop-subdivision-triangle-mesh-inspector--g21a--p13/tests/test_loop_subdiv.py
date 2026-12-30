import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from loop_subdiv import euler_characteristic, loop_subdivide, octahedron_mesh


class TestLoopSubdiv(unittest.TestCase):
    def test_octahedron_and_non_manifold_rejection(self):
        v, f = octahedron_mesh()
        self.assertEqual(euler_characteristic(v, f), 2)
        v1, f1 = loop_subdivide(v, f)
        self.assertEqual(len(f1), 32)
        self.assertEqual(euler_characteristic(v1, f1), 2)
        # Isolated vertex ignored by default
        v_iso = np.vstack([np.array([[0,0,0],[1,0,0],[0,1,0],[9,9,9]], dtype=float)])
        self.assertEqual(euler_characteristic(v_iso, [(0, 1, 2)]), 1)
        # Non-manifold edge rejected
        v_nm = np.array([[0,0,0],[1,0,0],[0,1,0],[0,-1,0],[0,0,1]], dtype=float)
        with self.assertRaises(ValueError):
            loop_subdivide(v_nm, [(0,1,2),(0,1,3),(0,1,4)])


if __name__ == "__main__":
    unittest.main()
