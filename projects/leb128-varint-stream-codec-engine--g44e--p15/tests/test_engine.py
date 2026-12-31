"""Unit tests for P15 LEB128 Varint Stream Codec Engine."""
import unittest

from src.engine import (
    decode_sleb128,
    decode_stream,
    decode_uleb128,
    encode_sleb128,
    encode_stream,
    encode_uleb128,
)


class TestLEB128(unittest.TestCase):
    def test_known_dwarf_vectors(self):
        # DWARF standard examples: 624485 -> 0xE5 0x8E 0x26; -123456 -> 0xC0 0xBB 0x78
        self.assertEqual(encode_uleb128(624485), bytes([0xE5, 0x8E, 0x26]))
        self.assertEqual(decode_uleb128(bytes([0xE5, 0x8E, 0x26])), (624485, 3))
        self.assertEqual(encode_sleb128(-123456), bytes([0xC0, 0xBB, 0x78]))
        self.assertEqual(decode_sleb128(bytes([0xC0, 0xBB, 0x78])), (-123456, 3))

    def test_stream_round_trip_and_64bit_bounds(self):
        u_vals = [0, 1, 127, 128, 16383, 16384, (1 << 32) - 1, (1 << 64) - 1]
        self.assertEqual(decode_stream(encode_stream(u_vals, signed=False), signed=False), u_vals)
        s_vals = [-(1 << 63), -129, -128, -65, -64, -1, 0, 1, 63, 64, (1 << 63) - 1]
        self.assertEqual(decode_stream(encode_stream(s_vals, signed=True), signed=True), s_vals)

    def test_error_handling(self):
        with self.assertRaises(ValueError):
            decode_uleb128(bytes([0x80]))  # truncated
        with self.assertRaises(ValueError):
            decode_uleb128(bytes([0x81, 0x00]))  # overlong 1
        with self.assertRaises(OverflowError):
            decode_uleb128(encode_uleb128(1 << 64), max_bits=64)
        with self.assertRaises(TypeError):
            encode_uleb128(True)


    def test_v2_sleb_streaming_overflow_and_max_bits_validation(self):
        with self.assertRaises(OverflowError):
            decode_sleb128(bytes([0x80] * 12 + [0x00]), max_bits=64)
        with self.assertRaises(ValueError):
            decode_sleb128(bytes([0x00]), max_bits=0)
        self.assertEqual(decode_stream(bytes([0x81, 0x00]), signed=False, reject_overlong=False), [1])


if __name__ == "__main__":
    unittest.main()
