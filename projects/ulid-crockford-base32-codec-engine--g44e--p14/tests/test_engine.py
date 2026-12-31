"""Unit tests for P14 ULID & Crockford Base32 Codec Engine."""
import unittest

from src.engine import (
    MAX_RANDOMNESS,
    MAX_TIMESTAMP_MS,
    MonotonicULIDGenerator,
    bytes_to_ulid,
    decode_ulid,
    encode_ulid,
    ulid_to_bytes,
    ulid_to_uuid,
    uuid_to_ulid,
)


class TestULIDCodec(unittest.TestCase):
    def test_round_trip_and_uuid_parity(self):
        cases = [
            (0, 0),
            (1700000000000, 12345678901234567890),
            (MAX_TIMESTAMP_MS, MAX_RANDOMNESS),
        ]
        for ts, rnd in cases:
            s = encode_ulid(ts, rnd)
            self.assertEqual(len(s), 26)
            self.assertEqual(decode_ulid(s), (ts, rnd))
            self.assertEqual(bytes_to_ulid(ulid_to_bytes(s)), s)
            self.assertEqual(uuid_to_ulid(ulid_to_uuid(s)), s)

    def test_crockford_aliases_and_overflow(self):
        s = encode_ulid(1700000000000, 0x0101010101)
        aliased = s.replace("0", "o").replace("1", "l")
        self.assertEqual(decode_ulid(aliased), decode_ulid(s))
        with self.assertRaises(ValueError):
            decode_ulid("8" + "0" * 25)  # overflow > 7ZZZZ...
        with self.assertRaises(ValueError):
            decode_ulid("U" * 26)  # 'U' is forbidden in Crockford Base32

    def test_monotonic_ordering(self):
        gen = MonotonicULIDGenerator()
        ids = [gen.generate(1750000000000) for _ in range(50)]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(set(ids)), 50)


    def test_backward_clock_drift_and_strict_hyphens(self):
        gen = MonotonicULIDGenerator()
        u1 = gen.generate(1750000000000)
        u2 = gen.generate(1749999999999)  # backward clock step
        self.assertGreater(u2, u1)
        with self.assertRaises(ValueError):
            decode_ulid("----" + u1 + "----")


if __name__ == "__main__":
    unittest.main()
