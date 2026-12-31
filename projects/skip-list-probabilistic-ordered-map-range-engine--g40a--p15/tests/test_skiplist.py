import unittest
from src.skiplist import SkipListMap


class TestSkipList(unittest.TestCase):
    def test_crud_and_range(self):
        sl = SkipListMap(seed=7)
        for k in [50, 10, 30, 20, 40, 25]:
            sl.put(k, k * 10)
        self.assertEqual(len(sl), 6)
        self.assertEqual(sl.get(30), 300)
        self.assertEqual(sl.range_items(20, 40), [(20, 200), (25, 250), (30, 300), (40, 400)])
        self.assertTrue(sl.delete(30))
        self.assertIsNone(sl.get(30))
        self.assertEqual(len(sl), 5)


if __name__ == "__main__":
    unittest.main()
