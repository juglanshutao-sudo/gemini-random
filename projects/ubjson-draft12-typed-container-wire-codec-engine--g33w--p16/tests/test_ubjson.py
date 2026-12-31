import unittest
from src.ubjson import encode, decode, UBJSONError


class TestUBJSON(unittest.TestCase):
    def test_roundtrip_all_types_and_typed_arrays(self):
        payload = {
            "null": None, "t": True, "f": False,
            "ints": [-100000, -5, 0, 42, 999999],
            "floats": [1.5, -2.25, 3.125, 4.0],
            "big": 10**30 + 7,
            "bin": b"\\x00\\x01\\xff",
            "nested": [{"k": "v"}, []],
        }
        wire = encode(payload)
        self.assertIn(b"[$l#", wire)
        self.assertIn(b"[$D#", wire)
        self.assertEqual(decode(wire), payload)

    def test_rejects_malformed_and_trailing(self):
        with self.assertRaises(UBJSONError):
            decode(b"[$l]")
        with self.assertRaises(UBJSONError):
            decode(encode(42) + b"extra")


if __name__ == "__main__":
    unittest.main()
