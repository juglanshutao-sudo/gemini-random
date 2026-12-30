import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from chacha20_poly1305 import aead_encrypt, aead_decrypt


class TestRFC8439AEAD(unittest.TestCase):
    def test_rfc8439_section_2_8_2_vector_and_tamper(self):
        # Official RFC 8439 Section 2.8.2 test vector
        key = bytes.fromhex(
            "808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f"
        )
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

        # Tamper rejection
        bad_ct = bytes([ct[0] ^ 0x01]) + ct[1:]
        with self.assertRaises(ValueError):
            aead_decrypt(key, nonce, bad_ct, aad, tag)


if __name__ == "__main__":
    unittest.main()
