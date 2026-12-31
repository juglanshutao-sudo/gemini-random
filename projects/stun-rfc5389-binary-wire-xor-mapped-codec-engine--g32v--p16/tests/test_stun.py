import unittest
from src.stun_codec import (
    BINDING_RESPONSE, ATTR_XOR_MAPPED_ADDRESS, ATTR_SOFTWARE, ATTR_ERROR_CODE,
    StunMessage, StunAttribute, encode_xor_mapped_address, decode_xor_mapped_address,
    encode_error_code, decode_error_code, encode_message, decode_message,
)


class TestStunCodec(unittest.TestCase):
    def test_ipv4_and_ipv6_xor_mapped_roundtrip_with_integrity_and_fingerprint(self):
        tx = bytes.fromhex("b7e7a701bc34d686fa87dfae")
        key = b"rfc5389-hmac-key"
        msg = StunMessage(BINDING_RESPONSE, tx, [
            StunAttribute(ATTR_SOFTWARE, b"gemini-stun"),
            StunAttribute(ATTR_XOR_MAPPED_ADDRESS, encode_xor_mapped_address("192.0.2.1", 32853, tx)),
            StunAttribute(ATTR_XOR_MAPPED_ADDRESS, encode_xor_mapped_address("2001:db8:1234:5678:11:2233:4455:6677", 32853, tx)),
            StunAttribute(ATTR_ERROR_CODE, encode_error_code(401, "Unauthorized")),
        ])
        wire = encode_message(msg, integrity_key=key, add_fingerprint=True)
        dec, checks = decode_message(wire, integrity_key=key)
        self.assertTrue(checks["integrity_valid"])
        self.assertTrue(checks["fingerprint_valid"])
        self.assertEqual(decode_xor_mapped_address(dec.attributes[1].value, tx), ("192.0.2.1", 32853))
        self.assertEqual(decode_xor_mapped_address(dec.attributes[2].value, tx), ("2001:db8:1234:5678:11:2233:4455:6677", 32853))
        self.assertEqual(decode_error_code(dec.attributes[3].value), (401, "Unauthorized"))

    def test_tampered_packet_fails_fingerprint_and_integrity(self):
        tx = bytes(range(12))
        key = b"secret"
        msg = StunMessage(BINDING_RESPONSE, tx, [StunAttribute(ATTR_SOFTWARE, b"hello")])
        wire = bytearray(encode_message(msg, integrity_key=key, add_fingerprint=True))
        wire[24] ^= 0xFF
        _, checks = decode_message(bytes(wire), integrity_key=key)
        self.assertFalse(checks["integrity_valid"])
        self.assertFalse(checks["fingerprint_valid"])


if __name__ == "__main__":
    unittest.main()
