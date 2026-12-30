import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from x25519 import is_all_zero, x25519


class TestX25519RFC7748V2(unittest.TestCase):
    def test_rfc7748_vectors_and_low_order_rejection(self):
        # RFC 7748 §5.2 Vector 1 & 2
        k1 = bytes.fromhex("a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4")
        u1 = bytes.fromhex("e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c")
        self.assertEqual(x25519(k1, u1).hex(), "c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552")

        k2 = bytes.fromhex("4b66e9d4d1b4673c5ad22691957d6af5c11b6421e0ea01d42ca4169e7918ba0d")
        u2 = bytes.fromhex("e5210f12786811d3f4b7959d0538ae2c31dbe7106fc03c3efc4cd549c715a493")
        self.assertEqual(x25519(k2, u2).hex(), "95cbde9476e8907d7aade45cb4b873f88b595a68799fa152e6f8f7647aac7957")

        # Low-order point u=0 and u=1 must produce all-zero and raise when reject_zero_output=True
        self.assertTrue(is_all_zero(x25519(k1, bytes(32))))
        with self.assertRaises(ValueError):
            x25519(k1, bytes([1] + [0] * 31), reject_zero_output=True)
        with self.assertRaises(ValueError):
            x25519(b"short", bytes(32))


if __name__ == "__main__":
    unittest.main()
