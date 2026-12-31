import unittest
from decimal import Decimal
from src.ubjson import encode, decode, UBJSONError


class TestUBJSONV2(unittest.TestCase):
    def test_roundtrip_and_typed_object_container(self):
        payload = {
            "null": None,
            "bools": [True, False],
            "ints": [-128, 0, 200, 32000, 10**9, 10**15, 10**25],
            "float": 2.718281828,
            "bytes": b"\x00\x01\x02\xfe\xff",
            "str": "hello-ubjson",
        }
        wire = encode(payload)
        self.assertEqual(decode(wire), payload)

        # R5: Draft-12 optimized typed object container {$U#U\x01U\x01a\x05}
        self.assertEqual(decode(b"{$U#U\x01U\x01a\x05"), {"a": 5})
        # High-precision Decimal
        self.assertEqual(decode(b"HU\x041.25"), Decimal("1.25"))

    def test_malformed_inputs_raise_ubjson_error(self):
        for bad in (b"i", b"[$", b"SU\x02\xff\xfe", b"HU\x03--4", b"{$U"):
            with self.assertRaises(UBJSONError):
                decode(bad)


if __name__ == "__main__":
    unittest.main()
