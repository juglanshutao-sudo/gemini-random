import unittest
from src.uuidv7 import UUIDv7Generator, parse_uuidv7_ms


class TestUUIDv7(unittest.TestCase):
    def test_monotonic_same_millisecond(self):
        gen = UUIDv7Generator()
        ids = [gen.generate(1700000000000) for _ in range(50)]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(set(ids)), 50)
        self.assertEqual(parse_uuidv7_ms(ids[0]), 1700000000000)

    def test_invalid_uuid(self):
        with self.assertRaises(ValueError):
            parse_uuidv7_ms("not-a-uuid")


if __name__ == "__main__":
    unittest.main()
