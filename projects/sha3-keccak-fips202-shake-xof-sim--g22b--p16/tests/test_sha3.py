import hashlib, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sha3_fips202 import sha3_256, sha3_512, shake_128, shake_256


class TestSHA3(unittest.TestCase):
    def test_matches_hashlib_and_nist_vectors(self):
        self.assertEqual(sha3_256(b"").hex(), "a7ffc6f8bf1ed76651c14756a061d662f580ff4de43b49fa82d80a4b80f8434a")
        for msg in (b"", b"abc", b"A" * 135, b"A" * 136, b"A" * 137, b"B" * 300):
            self.assertEqual(sha3_256(msg), hashlib.sha3_256(msg).digest())
            self.assertEqual(sha3_512(msg), hashlib.sha3_512(msg).digest())
            self.assertEqual(shake_128(msg, 64), hashlib.shake_128(msg).digest(64))
            self.assertEqual(shake_256(msg, 80), hashlib.shake_256(msg).digest(80))


if __name__ == "__main__":
    unittest.main()
