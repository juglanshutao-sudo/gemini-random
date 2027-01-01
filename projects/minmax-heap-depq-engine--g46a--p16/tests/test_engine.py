import random
import unittest

from src.engine import MinMaxHeap


class TestMinMaxHeap(unittest.TestCase):
    def test_randomized_depq_operations(self) -> None:
        rng = random.Random(4616)
        h: MinMaxHeap[int] = MinMaxHeap([rng.randint(-100, 100) for _ in range(40)])
        ref = sorted(h._a)
        h.verify_invariants()
        for _ in range(150):
            op = rng.randrange(3)
            if op == 0 or not ref:
                v = rng.randint(-100, 100)
                h.push(v)
                ref.append(v)
                ref.sort()
            elif op == 1:
                self.assertEqual(h.peek_min(), ref[0])
                self.assertEqual(h.pop_min(), ref.pop(0))
            else:
                self.assertEqual(h.peek_max(), ref[-1])
                self.assertEqual(h.pop_max(), ref.pop())
            h.verify_invariants()
            self.assertEqual(len(h), len(ref))

    def test_empty_errors(self) -> None:
        h: MinMaxHeap[int] = MinMaxHeap()
        for fn in (h.peek_min, h.peek_max, h.pop_min, h.pop_max):
            with self.assertRaises(IndexError):
                fn()


if __name__ == "__main__":
    unittest.main()
