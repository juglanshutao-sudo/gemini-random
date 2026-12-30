import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from catmull_clark import unit_cube_mesh, catmull_clark_step, euler_characteristic


class TestCatmullClark(unittest.TestCase):
    def test_cube_subdivision_topology_and_euler(self):
        v, f = unit_cube_mesh()
        self.assertEqual(euler_characteristic(v, f), 2)
        for expected_f in (24, 96, 384):
            v, f = catmull_clark_step(v, f)
            self.assertEqual(len(f), expected_f)
            self.assertTrue(all(len(face) == 4 for face in f))
            self.assertEqual(euler_characteristic(v, f), 2)


if __name__ == "__main__":
    unittest.main()
