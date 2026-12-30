import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from loop_subdiv import octahedron_mesh, loop_subdivide, euler_characteristic


class TestLoopSubdiv(unittest.TestCase):
    def test_octahedron_subdivision_and_euler(self):
        v, f = octahedron_mesh()
        self.assertEqual(euler_characteristic(v, f), 2)
        for expected_f in (32, 128, 512):
            v, f = loop_subdivide(v, f)
            self.assertEqual(len(f), expected_f)
            self.assertEqual(euler_characteristic(v, f), 2)


if __name__ == "__main__":
    unittest.main()
