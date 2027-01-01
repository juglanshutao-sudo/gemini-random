import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from cbor_codec import dumps, loads, CBORError, CBORTag


class TestCBOR(unittest.TestCase):
    def test_roundtrip_canonical_float_and_tags(self):
        payload = {"b": [1, -42, 1.0, 3.14, True, False, None, b"\x00\xff", CBORTag(1, 1363896240)], "a": "hello"}
        raw = dumps(payload)
        self.assertEqual(loads(raw, strict_deterministic=True), payload)
        self.assertEqual(dumps(1.0), b"\xf9\x3c\x00")
        self.assertEqual(dumps(float("nan")), b"\xf9\x7e\x00")

    def test_r5_dup_keys_and_strict_mode(self):
        with self.assertRaises(CBORError):
            loads(bytes.fromhex("a201020103"))  # duplicate key 1
        with self.assertRaises(CBORError):
            loads(bytes.fromhex("a2016161f56162"))  # 1 and True collision
        with self.assertRaises(CBORError):
            loads(bytes.fromhex("1801"), strict_deterministic=True)


if __name__ == "__main__":
    unittest.main()
