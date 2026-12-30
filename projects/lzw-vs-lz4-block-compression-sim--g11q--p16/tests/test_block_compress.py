import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from block_compress import lzw_compress, lzw_decompress, lz4_block_compress, lz4_block_decompress


class TestBlockCompress(unittest.TestCase):
    def test_roundtrip_workloads(self):
        samples = [
            b"",
            b"A" * 5000,
            (b'{"service":"auth","status":200,"latency_ms":12,"region":"ap-northeast-1"}\n' * 120),
            os.urandom(2048),
        ]
        for s in samples:
            c_lzw = lzw_compress(s)
            self.assertEqual(lzw_decompress(c_lzw), s)
            c_lz4 = lz4_block_compress(s)
            self.assertEqual(lz4_block_decompress(c_lz4), s)

    def test_compression_ratio_on_logs(self):
        logs = (b"2026-12-30T12:00:00Z INFO worker=04 status=OK latency=14ms\n" * 100)
        self.assertLess(len(lz4_block_compress(logs)), len(logs) * 0.25)
        self.assertLess(len(lzw_compress(logs)), len(logs) * 0.35)


if __name__ == "__main__":
    unittest.main()
