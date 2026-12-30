import hashlib, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from blake2s_rfc7693 import blake2s


class TestBLAKE2s(unittest.TestCase):
    def test_rfc7693_appendix_b_and_keyed_mac(self):
        # Official RFC 7693 Appendix B vector for "abc"
        expected_abc = "508c5e8c327c14e2e1a72ba34eeb452f37458b209ed63a294d999b4c86675982"
        self.assertEqual(blake2s(b"abc").hex(), expected_abc)
        # Cross-check against Python hashlib.blake2s across empty, multi-block, variable digest & keyed MAC
        for msg in (b"", b"a" * 64, b"b" * 130):
            for ds in (16, 32):
                self.assertEqual(blake2s(msg, digest_size=ds), hashlib.blake2s(msg, digest_size=ds).digest())
                self.assertEqual(blake2s(msg, digest_size=ds, key=b"secretkey"), hashlib.blake2s(msg, digest_size=ds, key=b"secretkey").digest())


if __name__ == "__main__":
    unittest.main()
