import os, sys, struct, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from msgpack_codec import dumps, loads, decode_timestamp, ExtType, Timestamp

class TestMsgPack(unittest.TestCase):
    def test_roundtrip_primitives_float32_ext_and_timestamps(self):
        payload = {
            "nil": None, "bools": [True, False],
            "ints": [-999999999999, -33, -32, -1, 0, 127, 128, 65536, 2**40],
            "float": 3.1415926535, "bin": b"\x00\xffhello",
            "ext": ExtType(42, b"custom"),
            "ts32": Timestamp(1700000000, 0),
            "ts64": Timestamp(1700000000, 123456789),
            "ts96": Timestamp(-100, 500),
        }
        self.assertEqual(loads(dumps(payload)), payload)
        f32 = dumps(1.5, use_float32=True)
        self.assertEqual(len(f32), 5)
        self.assertEqual(loads(f32), 1.5)

    def test_strict_guards_and_invalid_timestamp64(self):
        bad_ts64 = ExtType(-1, struct.pack(">Q", (1_000_000_000 << 34) | 123))
        with self.assertRaises(ValueError):
            decode_timestamp(bad_ts64)
        with self.assertRaises(ValueError):
            loads(b"\x82\xa1a\x01\xa1a\x02", strict=True)  # duplicate key
        with self.assertRaises(ValueError):
            loads(b"\xcc\x01", strict=True)  # non-canonical uint8(1)
        with self.assertRaises(ValueError):
            loads(b"\xa2\xff\xfe")  # invalid utf-8

if __name__ == "__main__":
    unittest.main()
