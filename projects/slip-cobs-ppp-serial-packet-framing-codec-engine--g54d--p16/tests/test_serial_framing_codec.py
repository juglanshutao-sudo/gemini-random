import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from serial_framing_codec import crc16_ccitt_false, slip_encode, slip_decode, cobs_encode, cobs_decode, pack_cobs_crc, unpack_cobs_crc


class TestSerialFramingCodec(unittest.TestCase):
    def test_crc16_ccitt_false_standard_vector(self):
        self.assertEqual(crc16_ccitt_false(b"123456789"), 0x29B1)

    def test_slip_and_cobs_roundtrip_fuzz(self):
        rng = random.Random(99)
        cases = [b"", b"\x00", b"\x00\x00", b"\xC0\xDB\xDC\xDD", bytes(range(256)), bytes([0x11] * 300)]
        for _ in range(40):
            cases.append(bytes(rng.randrange(256) for _ in range(rng.randrange(1, 320))))
        for data in cases:
            cobs = cobs_encode(data)
            self.assertNotIn(0x00, cobs[:-1])
            self.assertEqual(cobs_decode(cobs), data)
            self.assertEqual(unpack_cobs_crc(pack_cobs_crc(data)), data)
            if data:
                self.assertEqual(slip_decode(slip_encode(data)), [data])

    def test_bitflip_detected_by_crc(self):
        frame = bytearray(pack_cobs_crc(b"telemetry-packet-42"))
        frame[3] ^= 0x01
        with self.assertRaises(ValueError):
            unpack_cobs_crc(bytes(frame))


if __name__ == "__main__":
    unittest.main()
