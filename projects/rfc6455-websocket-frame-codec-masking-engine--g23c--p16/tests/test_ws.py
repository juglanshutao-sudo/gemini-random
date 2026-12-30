import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ws_codec import compute_accept_key, encode_frame, decode_frame
class TestRFC6455(unittest.TestCase):
    def test_rfc6455_official_handshake_vector(self):
        # RFC 6455 Section 1.3 official test vector
        self.assertEqual(compute_accept_key("dGhlIHNhbXBsZSBub25jZQ=="), "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=")
    def test_masked_and_extended_length_roundtrip(self):
        for payload in (b"Hello", b"A" * 300, b"B" * 70000):
            raw = encode_frame(payload, opcode=0x2, fin=True, mask_key=b"\x37\xfa\x21\x3d")
            frame, used = decode_frame(raw)
            self.assertEqual(used, len(raw))
            self.assertEqual(frame["payload"], payload)
            self.assertTrue(frame["masked"])
if __name__ == "__main__": unittest.main()
