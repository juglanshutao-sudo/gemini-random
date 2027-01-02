import unittest
from src.tak import TakBoard


class TestTak(unittest.TestCase):
    def test_road_win_and_capstone_flatten(self):
        b = TakBoard(3)
        b.place(0, 0, "F")  # P0
        b.place(1, 0, "S")  # P1 standing wall
        b.place(0, 1, "C")  # P0 capstone
        b.place(2, 2, "F")  # P1
        b.place(0, 2, "F")  # P0 completes top-row road!
        self.assertTrue(b.has_road(0))
        self.assertFalse(b.has_road(1))

    def test_size_guard(self):
        with self.assertRaises(ValueError):
            TakBoard(True)
        with self.assertRaises(ValueError):
            TakBoard(2)


if __name__ == "__main__":
    unittest.main()
