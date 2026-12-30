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
    def test_official_check_vectors_123456789(self):
        data = b"123456789"
        self.assertEqual(crc32_ieee(data), 0xCBF43926)
        self.assertEqual(crc32_ieee(data), zlib.crc32(data) & 0xFFFFFFFF)
        self.assertEqual(crc32c_castagnoli(data), 0xE3069283)
        self.assertEqual(adler32_rfc1950(data), 0x091E01DE)
        self.assertEqual(adler32_rfc1950(data), zlib.adler32(data) & 0xFFFFFFFF)

    def test_fnv1a_and_murmur3_vectors(self):
        self.assertEqual(fnv1a_32(b""), 0x811C9DC5)
        self.assertEqual(fnv1a_32(b"foobar"), 0xBF9CF968)
        self.assertEqual(fnv1a_64(b"foobar"), 0x85944171F73967E8)
        self.assertEqual(murmurhash3_x86_32(b"", 0), 0x00000000)
        self.assertEqual(murmurhash3_x86_32(b"hello", 0), 0x248BFA47)

    def test_murmur3_avalanche_beats_adler32(self):
        av_m3 = avalanche_score(murmurhash3_x86_32)
        av_ad = avalanche_score(adler32_rfc1950)
        self.assertGreater(av_m3, 0.45)
        self.assertLess(av_ad, 0.25)


if __name__ == "__main__":
    unittest.main()
