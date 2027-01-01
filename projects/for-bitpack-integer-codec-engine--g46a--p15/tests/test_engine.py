import unittest

from src.engine import (
    decode_delta_zigzag_block,
    decode_for_block,
    encode_delta_zigzag_block,
    encode_for_block,
    pack_fixed_width,
    unpack_fixed_width,
    zigzag_decode,
    zigzag_encode,
)


class TestForBitpackCodec(unittest.TestCase):
    def test_for_and_delta_zigzag_roundtrip_and_extremes(self) -> None:
        cases = [
            [],
            [42],
            [1000, 1000, 1000, 1000],
            [-500, -499, -502, -495, -510],
            [1700000000 + i * 5 + (i % 3) for i in range(64)],
            [-(1 << 63), (1 << 63) - 1, 0, -1, 1],
        ]
        for arr in cases:
            self.assertEqual(decode_for_block(encode_for_block(arr)), arr)
            self.assertEqual(decode_delta_zigzag_block(encode_delta_zigzag_block(arr)), arr)
        raw_bytes = 64 * 8
        comp = encode_delta_zigzag_block([1700000000 + i * 5 for i in range(64)])
        self.assertLess(len(comp), raw_bytes // 4)

    def test_validation_and_trailing_bytes(self) -> None:
        for v in (-100000, -1, 0, 1, 100000):
            self.assertEqual(zigzag_decode(zigzag_encode(v)), v)
        with self.assertRaises(TypeError):
            pack_fixed_width([True, False], 1)
        with self.assertRaises(TypeError):
            unpack_fixed_width(b"\xff", True, 1)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            encode_for_block([1 << 64])
        blob = encode_for_block([10, 20, 30])
        with self.assertRaises(ValueError):
            decode_for_block(blob + b"\xde\xad")


if __name__ == "__main__":
    unittest.main()
