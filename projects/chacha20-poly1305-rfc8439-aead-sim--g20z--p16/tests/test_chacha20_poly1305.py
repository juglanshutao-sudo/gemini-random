import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from chacha20_poly1305 import quarter_round, chacha20_block, chacha20_encrypt, poly1305_mac, aead_encrypt, aead_decrypt


class TestRFC8439AEAD(unittest.TestCase):
    def test_rfc8439_component_vectors(self):
        # RFC 8439 Section 2.1.1 Quarter Round test vector
        st = [0x11111111, 0x01020304, 0x9b8d6f43, 0x01234567]
        quarter_round(st, 0, 1, 2, 3)
        self.assertEqual(st, [0xea2a92f4, 0xcb1cf8ce, 0x4581472e, 0x5881c4bb])

        # RFC 8439 Section 2.5.2 Poly1305 test vector
        otk = bytes.fromhex("85d6be7857556d337f4452fe42d506a80103808afb0db2fd4abff6af4149f51b")
        msg = b"Cryptographic Forum Research Group"
        self.assertEqual(poly1305_mac(msg, otk), bytes.fromhex("a8061dc1305136c6c22b8baf0c0127a9"))

    def test_rfc8439_section_2_8_2_vector_tamper_and_overflow(self):
        key = bytes.fromhex("808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f")
        nonce = bytes.fromhex("070000004041424344454647")
        aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
        pt = (
            b"Ladies and Gentlemen of the class of '99: "
            b"If I could offer you only one tip for the future, "
            b"sunscreen would be it."
        )
        expected_ct = bytes.fromhex(
            "d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d6"
            "3dbea45e8ca9671282fafb69da92728b1a71de0a9e060b2905d6a5b67ecd3b36"
            "92ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc"
            "3ff4def08e4b7a9de576d26586cec64b6116"
        )
        expected_tag = bytes.fromhex("1ae10b594f09e26a7e902ecbd0600691")

        ct, tag = aead_encrypt(key, nonce, pt, aad)
        self.assertEqual(ct, expected_ct)
        self.assertEqual(tag, expected_tag)
        self.assertEqual(aead_decrypt(key, nonce, ct, aad, tag), pt)

        # Empty & 64-byte aligned roundtrips
        for test_pt in (b"", b"A" * 64):
            c2, t2 = aead_encrypt(key, nonce, test_pt, b"")
            self.assertEqual(aead_decrypt(key, nonce, c2, b"", t2), test_pt)

        # Tamper rejection on ct, aad, tag, and bad tag length
        with self.assertRaises(ValueError):
            aead_decrypt(key, nonce, bytes([ct[0] ^ 1]) + ct[1:], aad, tag)
        with self.assertRaises(ValueError):
            aead_decrypt(key, nonce, ct, aad + b"\x00", tag)
        with self.assertRaises(ValueError):
            aead_decrypt(key, nonce, ct, aad, bytes([tag[0] ^ 1]) + tag[1:])
        with self.assertRaises(ValueError):
            aead_decrypt(key, nonce, ct, aad, tag[:15])

        # 32-bit counter overflow guard
        with self.assertRaises(OverflowError):
            chacha20_encrypt(key, 0xFFFFFFFF, nonce, b"X" * 65)
        with self.assertRaises(OverflowError):
            chacha20_block(key, -1, nonce)


if __name__ == "__main__":
    unittest.main()
