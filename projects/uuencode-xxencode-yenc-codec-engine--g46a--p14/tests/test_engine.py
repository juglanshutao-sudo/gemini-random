import unittest

from src.engine import uu_decode, uu_encode, xx_decode, xx_encode, yenc_decode, yenc_encode


class TestBinaryCodecs(unittest.TestCase):
    def test_roundtrip_all_256_bytes_and_empty(self) -> None:
        for payload in (b"", b"\x00", b"\xff\x00\x0a\x0d=.", bytes(range(256))):
            fn, dec = uu_decode(uu_encode(payload, "t.bin"))
            self.assertEqual((fn, dec), ("t.bin", payload))
            self.assertEqual(xx_decode(xx_encode(payload)), payload)
            yfn, ydec = yenc_decode(yenc_encode(payload, "t.bin"))
            self.assertEqual((yfn, ydec), ("t.bin", payload))

    def test_yenc_dot_escaping_and_error_detection(self) -> None:
        blob = yenc_encode(b"\x04\x04\x00\x0a\x0d", "dots.bin", line_len=1)
        self.assertEqual(yenc_decode(blob)[1], b"\x04\x04\x00\x0a\x0d")

        enc = yenc_encode(b"hello world", "a.bin")
        tampered = enc.replace(b"crc32=", b"crc32=00000000 #")
        with self.assertRaises(ValueError):
            yenc_decode(tampered)

        with self.assertRaises(ValueError):
            yenc_encode(b"abc", line_len=0)
        bad_size = enc.replace(b"size=11", b"size=12")
        with self.assertRaises(ValueError):
            yenc_decode(bad_size)

        with self.assertRaises(ValueError):
            uu_decode("begin 644 a\nMabc\n`\nend\n")
        with self.assertRaises(ValueError):
            xx_decode("habc\n+\n")


if __name__ == "__main__":
    unittest.main()
