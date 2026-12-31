import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from base85_codec import decode_ascii85, decode_z85, encode_ascii85, encode_z85


class TestBase85(unittest.TestCase):
    def test_ascii85_and_z85(self):
        for payload in (b"", b"a", b"ab", b"abc", b"abcd", b"\x00\x00\x00\x00Hello!"):
            enc = encode_ascii85(payload, adobe=True)
            self.assertEqual(decode_ascii85(enc, adobe=True), payload)
        # RFC 32 Z85 test vector
        raw = bytes.fromhex("864fd26fb559f75b")
        z = encode_z85(raw)
        self.assertEqual(z, "HelloWorld")
        self.assertEqual(decode_z85(z), raw)


if __name__ == "__main__":
    unittest.main()
