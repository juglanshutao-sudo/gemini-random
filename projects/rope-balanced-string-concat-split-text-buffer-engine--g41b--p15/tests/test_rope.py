import unittest
from src.rope import Rope


class TestRope(unittest.TestCase):
    def test_concat_split_insert_delete(self):
        r = Rope("hello ").concat(Rope("world!"))
        self.assertEqual(str(r), "hello world!")
        self.assertEqual(r.char_at(6), "w")
        r2 = r.insert(6, "beautiful ")
        self.assertEqual(str(r2), "hello beautiful world!")
        r3 = r2.delete(6, 16)
        self.assertEqual(str(r3), "hello world!")


if __name__ == "__main__":
    unittest.main()
