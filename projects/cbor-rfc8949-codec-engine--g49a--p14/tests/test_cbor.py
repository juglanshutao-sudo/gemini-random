import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from cbor_codec import dumps, loads, CBORError


class TestCBOR(unittest.TestCase):
    def test_roundtrip_and_canonical_order(self):
        payload = {"b": [1, -42, 3.14, True, False, None, b"\x00\xff"], "a": "hello"}
        raw = dumps(payload)
        self.assertEqual(loads(raw), payload)
        # Canonical ordering: key "a" must appear before "b"
        self.assertLess(raw.index(b"a"), raw.index(b"b"))

    def test_errors_and_budget(self):
        with self.assertRaises(CBORError):
            loads(b"\xa1\x80\x01")  # unhashable list key in map
        with self.assertRaises(CBORError):
            loads(dumps([1, 2, 3, 4, 5]), max_items=3)
        with self.assertRaises(CBORError):
            loads(b"\x01\x02")  # trailing byte


if __name__ == "__main__":
    unittest.main()
