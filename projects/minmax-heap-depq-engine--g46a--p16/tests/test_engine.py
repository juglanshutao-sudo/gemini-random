import random
import unittest

from src.engine import MinMaxHeap


class TestMinMaxHeap(unittest.TestCase):
    def test_randomized_depq_vs_sorted_oracle(self) -> None:
        rng = random.Random(4616)
        h: MinMaxHeap[int] = MinMaxHeap()
        oracle: list[int] = []
        for _ in range(400):
            op = rng.choice(["push", "push", "pop_min", "pop_max"])
            if op == "push" or not oracle:
                v = rng.randint(-50, 50)
                h.push(v)
                oracle.append(v)
                oracle.sort()
            elif op == "pop_min":
                self.assertEqual(h.peek_min(), oracle[0])
                self.assertEqual(h.pop_min(), oracle.pop(0))
            else:
                self.assertEqual(h.peek_max(), oracle[-1])
                self.assertEqual(h.pop_max(), oracle.pop())
            h.verify_invariants()
            self.assertEqual(len(h), len(oracle))

    def test_build_duplicates_small_sizes_and_replace(self) -> None:
        h = MinMaxHeap([7, 7, 7, 7])
        h.verify_invariants()
        self.assertEqual(h.replace_min(2), 7)
        self.assertEqual(h.replace_max(10), 7)
        self.assertEqual(h.peek_min(), 2)
        self.assertEqual(h.peek_max(), 10)
        h.verify_invariants()

        for sz in (1, 2, 3):
            h2 = MinMaxHeap(list(range(sz, 0, -1)))
            h2.verify_invariants()
            self.assertEqual(h2.pop_max(), sz)
            h2.verify_invariants()
            if h2:
                self.assertEqual(h2.pop_min(), 1)
                h2.verify_invariants()

        empty: MinMaxHeap[int] = MinMaxHeap()
        self.assertFalse(bool(empty))
        with self.assertRaises(IndexError):
            empty.pop_min()
        with self.assertRaises(IndexError):
            empty.pop_max()


if __name__ == "__main__":
    unittest.main()
