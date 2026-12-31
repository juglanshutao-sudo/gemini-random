import unittest
from src.proto_wire import (
    WIRE_VARINT, WIRE_I64, WIRE_LEN, WIRE_I32,
    zigzag_encode, zigzag_decode, encode_varint, decode_varint, encode_fields, decode_fields,
)


class TestProtoWire(unittest.TestCase):
    def test_zigzag_and_varint_roundtrip(self):
        for v in [0, -1, 1, -2, 2, -2147483648, 2147483647]:
            self.assertEqual(zigzag_decode(zigzag_encode(v, 32)), v)
        for u in [0, 1, 127, 128, 300, 16384, (1 << 63) - 1]:
            raw = encode_varint(u)
            dec, pos = decode_varint(raw)
            self.assertEqual(dec, u)
            self.assertEqual(pos, len(raw))

    def test_fields_roundtrip_and_strict_rejections(self):
        msg = [(1, WIRE_VARINT, 150), (2, WIRE_LEN, b"testing"), (3, WIRE_I32, 0xDEADBEEF), (4, WIRE_I64, 0x0102030405060708)]
        wire = encode_fields(msg)
        self.assertEqual(decode_fields(memoryview(wire)), msg)
        with self.assertRaises(TypeError):
            encode_varint(True)
        with self.assertRaises(ValueError):
            decode_varint(b"\x80\x00")
        with self.assertRaises(ValueError):
            zigzag_decode(1 << 64)
