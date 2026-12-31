import unittest
from src.core import morton_encode, morton_decode, range_query_runs


class TestMortonZOrder(unittest.TestCase):
    def test_roundtrip_and_bit_pattern(self):
        # x=5 (0b101), y=3 (0b011) -> interleaved = 0b011011 = 27? Let's check:
        # bit0: x0=1, bit1: y0=1, bit2: x1=0, bit3: y1=1, bit4: x2=1, bit5: y2=0 => 1+2+8+16 = 27
        self.assertEqual(morton_encode(5, 3), 27)
        self.assertEqual(morton_decode(27), (5, 3))
        for x in (0, 1, 7, 255, 65535):
            for y in (0, 2, 13, 1024, 65535):
                self.assertEqual(morton_decode(morton_encode(x, y)), (x, y))

    def test_quadrant_locality(self):
        # Aligned 4x4 quadrant on 16x16 grid is 1 single contiguous run in Morton vs 4 runs in Row-Major
        res = range_query_runs(4, 0, 0, 3, 3)
        self.assertEqual(res["cells"], 16)
        self.assertEqual(res["morton_runs"], 1)
        self.assertEqual(res["row_major_runs"], 4)

    def test_validation(self):
        with self.assertRaises(ValueError):
            morton_encode(-1, 0)
        with self.assertRaises(ValueError):
            morton_encode(True, 0)


if __name__ == "__main__":
    unittest.main()
