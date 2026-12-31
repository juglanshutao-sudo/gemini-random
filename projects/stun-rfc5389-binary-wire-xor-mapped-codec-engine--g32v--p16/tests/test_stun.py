import unittest
from src.stun_codec import (
    BINDING_RESPONSE, ATTR_MAPPED_ADDRESS, ATTR_XOR_MAPPED_ADDRESS, ATTR_SOFTWARE, ATTR_ERROR_CODE,
    StunMessage, StunAttribute, encode_mapped_address, decode_mapped_address,
    encode_xor_mapped_address, decode_xor_mapped_address,
    encode_error_code, decode_error_code, encode_message, decode_message,
)


class TestStunCodec(unittest.TestCase):
    def test_mapped_and_xor_mapped_roundtrip_with_integrity_and_fingerprint(self):
        tx = bytes.fromhex("b7e7a701bc34d686fa87dfae")
        key = b"rfc5389-hmac-key"
        msg = StunMessage(BINDING_RESPONSE, tx, [
            StunAttribute(ATTR_SOFTWARE, b"gemini-stun"),
            StunAttribute(ATTR_MAPPED_ADDRESS, encode_mapped_address("192.0.2.1", 32853)),
            StunAttribute(ATTR_XOR_MAPPED_ADDRESS, encode_xor_mapped_address("192.0.2.1", 32853, tx)),
            StunAttribute(ATTR_XOR_MAPPED_ADDRESS, encode_xor_mapped_address("2001:db8:1234:5678:11:2233:4455:6677", 32853, tx)),
            StunAttribute(ATTR_ERROR_CODE, encode_error_code(401, "Unauthorized")),
        ])
        wire = encode_message(msg, integrity_key=key, add_fingerprint=True)
        dec, checks = decode_message(wire, integrity_key=key)
        self.assertTrue(checks["integrity_valid"])
        self.assertTrue(checks["fingerprint_valid"])
        self.assertEqual(checks["unknown_comprehension_required"], [])
        self.assertEqual(decode_mapped_address(dec.attributes[1].value), ("192.0.2.1", 32853))
        self.assertEqual(decode_xor_mapped_address(dec.attributes[2].value, tx), ("192.0.2.1", 32853))
        self.assertEqual(decode_xor_mapped_address(dec.attributes[3].value, tx), ("2001:db8:1234:5678:11:2233:4455:6677", 32853))
        self.assertEqual(decode_error_code(dec.attributes[4].value), (401, "Unauthorized"))

    def test_strict_padding_unknown_cr_port_and_tamper(self):
        tx = bytes(range(12))
        with self.assertRaises(ValueError):
            encode_xor_mapped_address("192.0.2.1", 70000, tx)
        msg_unk = StunMessage(BINDING_RESPONSE, tx, [StunAttribute(0x0055, b"a")])
        wire = bytearray(encode_message(msg_unk))
        _, checks = decode_message(bytes(wire))
        self.assertEqual(checks["unknown_comprehension_required"], [0x0055])
        # Corrupt padding byte -> strict mode raises ValueError
        wire[-1] = 0xAA
        with self.assertRaises(ValueError):
            decode_message(bytes(wire), strict=True)


if __name__ == "__main__":
    unittest.main()
