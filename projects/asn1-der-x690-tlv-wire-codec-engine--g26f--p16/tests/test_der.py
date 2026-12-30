import unittest
from src.der import BitString, DERError, OID, decode_der, encode_der


class TestAsn1DerV2(unittest.TestCase):
    def test_round_trip_x509_like_structure(self):
        obj = [
            OID((1, 2, 840, 113549, 1, 1, 11)), None, True, False,
            0, 127, 128, -128, -129, 65537, b"\xde\xad\xbe\xef",
            "CN=example.org", BitString(b"\xA0", unused_bits=4), frozenset({"b", "a", "cc"}),
        ]
        self.assertEqual(decode_der(encode_der(obj)), obj)

    def test_set_with_unhashable_sequence_decodes_safely(self):
        # SET { SEQUENCE { NULL } }
        self.assertEqual(decode_der(b"\x31\x04\x30\x02\x05\x00"), ([None],))

    def test_rejects_non_canonical_ber_and_v2_redteam_cases(self):
        bad_inputs = [
            b"\x01\x01\x01",                   # non-0xFF boolean
            b"\x02\x02\x00\x05",               # redundant leading 0x00 in int
            b"\x02\x02\xff\x80",               # redundant leading 0xFF in neg int
            b"\x30\x80\x05\x00\x00\x00",       # indefinite length
            b"\x04\x81\x01\xaa",               # non-minimal length
            b"\x05\x00\x00",                   # trailing garbage
            b"\x06\x02\x2a\x80",               # non-minimal OID subidentifier
            b"\x31\x06\x02\x01\x01\x02\x01\x01", # duplicate SET element
            b"\x31\x06\x02\x01\x02\x02\x01\x01", # unsorted SET
            b"\x03\x02\x04\xaf",               # non-zero unused bits in BIT STRING
            b"\x1f\x20\x00",                   # unsupported high-tag form
        ]
        for raw in bad_inputs:
            with self.assertRaises(DERError, msg=f"Should reject {raw.hex()}"):
                decode_der(raw)
        with self.assertRaises(DERError):
            encode_der(OID((1, -1)))


if __name__ == "__main__":
    unittest.main()
