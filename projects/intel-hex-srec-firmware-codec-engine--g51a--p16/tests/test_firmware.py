import unittest
from src.firmware_codec import encode_ihex, decode_ihex, encode_srec, decode_srec


class TestFirmwareCodec(unittest.TestCase):
    def test_ihex_roundtrip_32bit(self):
        segs = {0x00001000: b"\xDE\xAD\xBE\xEF", 0x08000000: bytes(range(32))}
        txt = encode_ihex(segs)
        mem = decode_ihex(txt)
        self.assertEqual(mem[0x00001000], 0xDE)
        self.assertEqual(mem[0x0800001F], 31)

    def test_srec_roundtrip_and_checksum_error(self):
        segs = {0x00020000: b"HELLO_MCU_2027"}
        txt = encode_srec(segs)
        mem = decode_srec(txt)
        self.assertEqual(bytes(mem[0x00020000 + i] for i in range(14)), b"HELLO_MCU_2027")
        bad = txt[:-3] + "00\n"
        with self.assertRaises(ValueError):
            decode_srec(bad)

    def test_v2_srec_missing_term_and_truncated(self):
        with self.assertRaises(ValueError):
            decode_srec("")
        with self.assertRaises(ValueError):
            decode_srec("S1051000DEAD97")
        with self.assertRaises(ValueError):
            decode_srec("S30201FC")
        with self.assertRaises(ValueError):
            decode_ihex(":00000001FF\nGARBAGE")

if __name__ == "__main__":
    unittest.main()
