import datetime, os, struct, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from bson_codec import Binary, ObjectId, decode_document, encode_document

class TestBsonCodec(unittest.TestCase):
    def test_roundtrip_all_types(self):
        doc = {
            "_id": ObjectId("507f1f77bcf86cd799439011"),
            "i32": 42,
            "i64": 2**40,
            "dbl": 3.14159,
            "flag": True,
            "nil": None,
            "bin0": b"\xde\xad\xbe\xef",
            "uuid": Binary(b"\x01" * 16, subtype=4),
            "ts": datetime.datetime(2026, 12, 30, 12, 0, 0, tzinfo=datetime.timezone.utc),
            "arr": [1, "two", {"three": 3}],
        }
        raw = encode_document(doc)
        self.assertEqual(decode_document(raw), doc)

    def test_fuzz_bounds_and_invalid_array_and_oob_ts(self):
        # Truncated double inside valid outer envelope
        bad_dbl = struct.pack("<i", 10) + b"\x01k\x00\x01\x02\x00"
        with self.assertRaises(ValueError):
            decode_document(bad_dbl)
        # Non-sequential array keys
        bad_arr_sub = encode_document({"1": 99})
        bad_arr = struct.pack("<i", 4 + 1 + 2 + len(bad_arr_sub) + 1) + b"\x04a\x00" + bad_arr_sub + b"\x00"
        with self.assertRaises(ValueError):
            decode_document(bad_arr)
        # Out-of-range int64 timestamp
        bad_ts = struct.pack("<i", 4 + 1 + 2 + 8 + 1) + b"\x09t\x00" + struct.pack("<q", 2**62) + b"\x00"
        with self.assertRaises(ValueError):
            decode_document(bad_ts)

if __name__ == "__main__":
    unittest.main()
