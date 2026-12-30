import datetime, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from bson_codec import ObjectId, encode_document, decode_document

class TestBson(unittest.TestCase):
    def test_roundtrip_and_strict(self):
        oid = ObjectId("507f1f77bcf86cd799439011")
        ts = datetime.datetime(2026, 12, 31, 12, 0, 0, tzinfo=datetime.timezone.utc)
        doc = {"_id": oid, "i32": 42, "i64": 10**12, "f": 3.25, "s": "hello", "b": b"\x01\x02", "ok": True, "n": None, "ts": ts, "arr": [1, "x", {"k": 9}]}
        raw = encode_document(doc)
        self.assertEqual(decode_document(raw, strict=True), doc)
        with self.assertRaises(ValueError):
            decode_document(raw + b"\x00", strict=True)

if __name__ == "__main__":
    unittest.main()
