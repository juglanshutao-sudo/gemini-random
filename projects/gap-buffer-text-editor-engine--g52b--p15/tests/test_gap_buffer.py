import unittest
from src.gap_buffer import GapBuffer


class TestGapBuffer(unittest.TestCase):
    def test_insert_move_delete_undo_redo(self):
        gb = GapBuffer("hello world", gap_size=4)
        gb.move(5)
        gb.insert(", brave")
        self.assertEqual(gb.text(), "hello, brave world")
        gb.delete(6)
        self.assertEqual(gb.text(), "hello, world")
        self.assertTrue(gb.undo())
        self.assertEqual(gb.text(), "hello, brave world")
        self.assertTrue(gb.redo())
        self.assertEqual(gb.text(), "hello, world")

    def test_v2_type_guards(self):
        with self.assertRaises(ValueError):
            GapBuffer("a", gap_size=True)
        gb = GapBuffer("abc")
        with self.assertRaises(TypeError):
            gb.insert(["x"])
        with self.assertRaises(TypeError):
            gb.delete(True)


if __name__ == "__main__":
    unittest.main()
