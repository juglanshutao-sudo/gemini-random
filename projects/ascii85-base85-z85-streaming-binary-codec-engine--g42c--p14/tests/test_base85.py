import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from base85_codec import (
    Ascii85StreamDecoder,
    Ascii85StreamEncoder,
    decode_ascii85,
    decode_z85,
    encode_ascii85,
    encode_z85,
)


class TestBase85(unittest.TestCase):
    def test_ascii85_and_z85_vectors(self):
        self.assertEqual(encode_ascii85(b"\x00\x00\x00\x00"), "<~z~>")
        self.assertEqual(decode_ascii85("<~z~>"), b"\x00\x00\x00\x00")
        self.assertEqual(encode_ascii85(b"    ", fold_spaces=True), "<~y~>")
        self.assertEqual(decode_ascii85("<~y~>"), b"    ")
        for payload in (b"", b"A", b"AB", b"ABC", b"ABCD", b"Hello, Base85 World!"):
            self.assertEqual(decode_ascii85(encode_ascii85(payload)), payload)
        z_in = bytes([0x86, 0x4F, 0xD2, 0x6F, 0xB5, 0x59, 0xF7, 0x5B])
        self.assertEqual(encode_z85(z_in), "HelloWorld")
        self.assertEqual(decode_z85("HelloWorld"), z_in)

    def test_streaming_arbitrary_chunks_and_delimiter_strictness(self):
        payload = b"\x00\x00\x00\x00Streamed ASCII85 Payload!    123"
        enc = Ascii85StreamEncoder(adobe=True, fold_spaces=True)
        parts = [enc.feed(payload[i : i + 3]) for i in range(0, len(payload), 3)]
        parts.append(enc.finish())
        encoded = "".join(parts)
        dec = Ascii85StreamDecoder(adobe=True, fold_spaces=True)
        for i in range(0, len(encoded), 2):
            dec.feed(encoded[i : i + 2])
        self.assertEqual(dec.finish(), payload)
        with self.assertRaises(ValueError):
            decode_ascii85("< ~z~ >")


if __name__ == "__main__":
    unittest.main()
