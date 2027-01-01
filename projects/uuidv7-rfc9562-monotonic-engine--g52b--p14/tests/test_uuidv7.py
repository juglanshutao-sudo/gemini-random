import unittest
from src.uuidv7 import UUIDv7Generator, parse_uuidv7_ms


class TestUUIDv7(unittest.TestCase):
    def test_monotonic_same_millisecond(self):
        gen = UUIDv7Generator()
        ids = [gen.generate(1700000000000) for _ in range(50)]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(parse_uuidv7_ms(ids[0]), 1700000000000)

    def test_v2_rollover_overflow_and_trailing_newline(self):
        gen = UUIDv7Generator()
        gen._last_ms = (1 << 48) - 1
        gen._seq = 0xFFF
        with self.assertRaises(OverflowError):
            gen.generate((1 << 48) - 1)
        with self.assertRaises(ValueError):
            parse_uuidv7_ms("018b2f19-e5b2-7000-8000-000000000000\n")


if __name__ == "__main__":
    unittest.main()
