import math
import unittest
from src.engine import CBORDecodeError, CBORTag, dumps, loads


class TestCBORRFC8949(unittest.TestCase):
    def test_rfc8949_appendix_a_vectors(self):
        vectors = [
            (0, "00"),
            (23, "17"),
            (24, "1818"),
            (1000, "1903e8"),
            (-1, "20"),
            (-100, "3863"),
            (False, "f4"),
            (True, "f5"),
            (None, "f6"),
            (1.5, "f93e00"),
            (100000.0, "fa47c35000"),
            ("IETF", "6449455446"),
            ([1, [2, 3], [4, 5]], "8301820203820405"),
            ({"a": 1, "b": [2, 3]}, "a26161016162820203"),
            (CBORTag(1, 1363896240), "c11a514b67b0"),
        ]
        for obj, expected_hex in vectors:
            encoded = dumps(obj, deterministic=True)
            self.assertEqual(encoded.hex(), expected_hex, f"Failed encoding {obj!r}")
            decoded = loads(encoded, strict_canonical=True)
            self.assertEqual(decoded, obj)

    def test_deterministic_map_key_sorting(self):
        # RFC 8949 Section 4.2.1 bytewise lexicographic order:
        # 10 -> 0x0a, 100 -> 0x1864, -1 -> 0x20, "z" -> 0x617a, "aa" -> 0x626161
        d1 = {"aa": 1, "z": 2, -1: 3, 100: 4, 10: 5}
        d2 = {10: 5, 100: 4, -1: 3, "z": 2, "aa": 1}
        b1 = dumps(d1, deterministic=True)
        b2 = dumps(d2, deterministic=True)
        self.assertEqual(b1, b2)
        self.assertEqual(loads(b1, strict_canonical=True), d1)

    def test_indefinite_length_and_malformed_rejection(self):
        # Indefinite array [1, 2]
        self.assertEqual(loads(bytes.fromhex("9f0102ff")), [1, 2])
        # Canonical NaN
        self.assertTrue(math.isnan(loads(dumps(float("nan")))))
        # Non-canonical integer rejected in strict mode (24 encoded as uint16)
        with self.assertRaises(CBORDecodeError):
            loads(bytes.fromhex("190018"), strict_canonical=True)
        # Truncated input rejected
        with self.assertRaises(CBORDecodeError):
            loads(bytes.fromhex("644945"))


    def test_strict_canonical_rejects_indefinite_noncanonical_float_and_dup_keys(self):
        # Indefinite array rejected in strict mode
        with self.assertRaises(CBORDecodeError):
            loads(bytes.fromhex("9f0102ff"), strict_canonical=True)
        # Non-canonical float32 for 1.5 (should be float16 f93e00)
        with self.assertRaises(CBORDecodeError):
            loads(bytes.fromhex("fa3fc00000"), strict_canonical=True)
        # Non-canonical NaN payload f97e01
        with self.assertRaises(CBORDecodeError):
            loads(bytes.fromhex("f97e01"), strict_canonical=True)
        # Nested indefinite bstr forbidden even in non-strict mode (RFC 8949 §3.2.3)
        with self.assertRaises(CBORDecodeError):
            loads(bytes.fromhex("5f5f4161ffff"))
        # Duplicate key in indefinite map rejected
        with self.assertRaises(CBORDecodeError):
            loads(bytes.fromhex("bf616101616102ff"))


if __name__ == "__main__":
    unittest.main()
