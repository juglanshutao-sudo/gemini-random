import unittest, sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ws_codec import compute_accept_key, encode_frame, decode_frame

class TestWebSocketV2(unittest.TestCase):
    def test_rfc6455_handshake_and_boundaries(self):
        self.assertEqual(compute_accept_key("dGhlIHNhbXBsZSBub25jZQ=="), "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=")
        for n in (0, 125, 126, 65535, 65536):
            raw = bytes([i & 255 for i in range(n)])
            f = encode_frame(raw, opcode=0x2, masked=(n % 2 == 0), mask_key=b"\x37\xfa\x21\x3d")
            d = decode_frame(f)
            self.assertEqual(d["payload"], raw)

    def test_strict_rejects_control_fragment_oversize_rsv_nonminimal_and_bad_close(self):
        with self.assertRaises(ValueError):
            encode_frame(b"ping", opcode=0x9, fin=False)
        with self.assertRaises(ValueError):
            encode_frame(b"x" * 126, opcode=0x9, fin=True)
        with self.assertRaises(ValueError):
            decode_frame(bytes([0x91, 0x00]))  # RSV1=1
        with self.assertRaises(ValueError):
            decode_frame(struct.pack("!BBH", 0x81, 126, 5) + b"hello")  # non-minimal 16-bit
        with self.assertRaises(ValueError):
            decode_frame(struct.pack("!BBQ", 0x82, 127, 1 << 63))  # 64-bit MSB=1
        with self.assertRaises(ValueError):
            encode_frame(struct.pack("!H", 1005), opcode=0x8)  # forbidden close code 1005
        with self.assertRaises(ValueError):
            encode_frame(b"\x03", opcode=0x8)  # 1-byte close payload

if __name__ == "__main__":
    unittest.main()
