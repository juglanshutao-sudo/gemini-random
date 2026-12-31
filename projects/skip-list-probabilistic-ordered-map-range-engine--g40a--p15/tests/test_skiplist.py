import unittest
from src.skiplist import SkipListMap


class TestSkipList(unittest.TestCase):
    def test_crud_range_and_floor_ceiling(self):
        sl = SkipListMap(seed=42)
        for k in [50, 10, 30, 20, 40]:
            sl.put(k, f"v{k}")
        self.assertEqual(len(sl), 5)
        self.assertEqual(sl.get(30), "v30")
        self.assertEqual(sl.floor(25), (20, "v20"))
        self.assertEqual(sl.ceiling(25), (30, "v30"))
        self.assertIsNone(sl.floor(5))
        self.assertIsNone(sl.ceiling(99))
        self.assertEqual(sl.range_items(15, 45), [(20, "v20"), (30, "v30"), (40, "v40")])
        self.assertTrue(sl.delete(30))
        self.assertFalse(sl.delete(999))
        self.assertIsNone(sl.get(30))
        self.assertEqual(len(sl), 4)

    def test_nan_and_bool_regressions(self):
        sl = SkipListMap(seed=0)
        sl.put(10, "a")
        with self.assertRaises(ValueError):
            sl.put(float("nan"), "x")
        with self.assertRaises(ValueError):
            sl.get(float("nan"))
        with self.assertRaises(TypeError):
            sl.put(True, "b")
        with self.assertRaises(TypeError):
            SkipListMap(seed=True)
        self.assertEqual(sl.range_items(0, 20), [(10, "a")])


if __name__ == "__main__":
    unittest.main()
