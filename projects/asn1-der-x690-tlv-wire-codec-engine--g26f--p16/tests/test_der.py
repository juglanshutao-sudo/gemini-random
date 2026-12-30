import unittest
from src.der import BitString, DERError, OID, decode_der, encode_der


class TestAsn1Der(unittest.TestCase):
    def test_round_trip_x509_like_structure(self):
        # sha256WithRSAEncryption OID 1.2.840.113549.1.1.11
        obj = [
            OID((1, 2, 840, 113549, 1, 1, 11)),
            None,
            True,
            False,
            0,
            127,
            128,
            -128,
            -129,
            65537,
            b"\xde\xad\xbe\xef",
            "CN=example.org",
            BitString(b"\xA0", unused_bits=4),
            frozenset({"b", "a", "cc"}),
        ]
        wire = encode_der(obj)
        decoded = decode_der(wire)
        self.assertEqual(decoded, obj)

    def test_rejects_non_canonical_ber_encodings(self):
        bad_inputs = [
            b"\x01\x01\x01",            # non-0xFF boolean true
            b"\x02\x02\x00\x05",        # redundant leading 0x00 in positive int
            b"\x02\x02\xff\x80",        # redundant leading 0xFF in negative int
            b"\x30\x80\x05\x00\x00\x00", # indefinite length
            b"\x04\x81\x01\xaa",        # non-minimal long-form length for 1
            b"\x05\x00\x00",            # trailing garbage byte
            b"\x06\x02\x2a\x80",        # non-minimal OID subidentifier
        ]
        for raw in bad_inputs:
            with self.assertRaises(DERError, msg=f"Should reject {raw.hex()}"):
                decode_der(raw)


if __name__ == "__main__":
    unittest.main()
