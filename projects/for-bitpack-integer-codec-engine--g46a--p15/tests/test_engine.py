import unittest

from src.engine import (
    decode_delta_zigzag_block,
    decode_for_block,
    encode_delta_zigzag_block,
    encode_for_block,
    zigzag_decode,
    zigzag_encode,
)


class TestFORBitpack(unittest.TestCase):
    def test_for_and_delta_compression_roundtrip(self) -> None:
        ts = [1700000000 + i * 5 + (i % 3) for i in range(256)]
        for_blob = encode_for_block(ts)
        self.assertEqual(decode_for_block(for_blob), ts)
        dz_blob = encode_delta_zigzag_block(ts)
        self.assertEqual(decode_delta_zigzag_block(dz_blob), ts)
        # Delta-ZigZag compresses 256 64-bit timestamps (2048 B raw) well below 200 bytes
        self.assertLess(len(dz_blob), 200)

    def test_edge_cases(self) -> None:
        self.assertEqual(decode_for_block(encode_for_block([])), [])
        self.assertEqual(decode_for_block(encode_for_block([42, 42, 42])), [42, 42, 42])
        self.assertEqual(decode_delta_zigzag_block(encode_delta_zigzag_block([-10, -15, 20, 20])), [-10, -15, 20, 20])
        for x in (-1000, -1, 0, 1, 1000):
            self.assertEqual(zigzag_decode(zigzag_encode(x)), x)


if __name__ == "__main__":
    unittest.main()
