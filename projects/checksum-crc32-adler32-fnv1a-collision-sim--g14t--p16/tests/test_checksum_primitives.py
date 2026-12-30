import sys
import zlib
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from checksum_primitives import (
    adler32_rfc1950,
    avalanche_score,
    crc32_ieee,
    crc32c_castagnoli,
    fnv1a_32,
    fnv1a_64,
    murmurhash3_x86_32,
)


class TestChecksumPrimitives(unittest.TestCase):
    def test_official_check_vectors_and_streaming(self):
        data = b"123456789"
        self.assertEqual(crc32_ieee(data), 0xCBF43926)
        self.assertEqual(crc32_ieee(b"6789", crc32_ieee(b"12345")), 0xCBF43926)
        self.assertEqual(crc32c_castagnoli(data), 0xE3069283)
        self.assertEqual(crc32c_castagnoli(b"6789", crc32c_castagnoli(b"12345")), 0xE3069283)
        self.assertEqual(adler32_rfc1950(data), 0x091E01DE)
        self.assertEqual(adler32_rfc1950(b"6789", adler32_rfc1950(b"12345")), 0x091E01DE)
        self.assertEqual(crc32_ieee(b""), zlib.crc32(b"") & 0xFFFFFFFF)
        self.assertEqual(adler32_rfc1950(b""), zlib.adler32(b"") & 0xFFFFFFFF)

    def test_fnv1a_and_murmur3_tail_lengths_and_seed(self):
        self.assertEqual(fnv1a_32(b"foobar"), 0xBF9CF968)
        self.assertEqual(fnv1a_64(b"foobar"), 0x85944171F73967E8)
        self.assertEqual(murmurhash3_x86_32(b"", 0), 0x00000000)
        self.assertEqual(murmurhash3_x86_32(b"hello", 0), 0x248BFA47)
        # Tail lengths 2 and 3 + non-zero seed
        self.assertNotEqual(murmurhash3_x86_32(b"ab", 0), murmurhash3_x86_32(b"ab", 42))
        self.assertNotEqual(murmurhash3_x86_32(b"abc", 0), murmurhash3_x86_32(b"abd", 0))

    def test_avalanche_64bit_and_burst_error_detection(self):
        av64 = avalanche_score(fnv1a_64, out_bits=64)
        self.assertGreater(av64, 0.35)
        self.assertLess(av64, 0.65)
        # Burst error <= 32 bits detected by CRC-32C
        msg = bytearray(b"The quick brown fox jumps over the lazy dog")
        base_crc = crc32c_castagnoli(bytes(msg))
        for pos in range(0, len(msg) - 4, 5):
            corrupted = bytearray(msg)
            corrupted[pos] ^= 0xFF
            corrupted[pos + 1] ^= 0xAA
            corrupted[pos + 2] ^= 0x55
            corrupted[pos + 3] ^= 0x0F
            self.assertNotEqual(crc32c_castagnoli(bytes(corrupted)), base_crc)


if __name__ == "__main__":
    unittest.main()
