import unittest

from src.engine import uu_decode, uu_encode, xx_decode, xx_encode, yenc_decode, yenc_encode


class TestHistoricCodecs(unittest.TestCase):
    def test_all_byte_values_roundtrip(self) -> None:
        raw = bytes(range(256)) + b"\x00\r\n=.Hello World!"
        self.assertEqual(uu_decode(uu_encode(raw)), raw)
        self.assertEqual(xx_decode(xx_encode(raw)), raw)
        self.assertEqual(yenc_decode(yenc_encode(raw)), raw)
        # Empty payload
        self.assertEqual(uu_decode(uu_encode(b"")), b"")
        self.assertEqual(xx_decode(xx_encode(b"")), b"")
        self.assertEqual(yenc_decode(yenc_encode(b"")), b"")

    def test_yenc_crc_error(self) -> None:
        enc = bytearray(yenc_encode(b"integrity check"))
        enc[-5] = ord("0") if enc[-5] != ord("0") else ord("1")
        with self.assertRaises(ValueError):
            yenc_decode(bytes(enc))


if __name__ == "__main__":
    unittest.main()
