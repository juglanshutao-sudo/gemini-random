import hashlib, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from blake2s_rfc7693 import BLAKE2s, blake2s


class TestBLAKE2s(unittest.TestCase):
    def test_rfc7693_vectors_salt_person_and_streaming(self):
        self.assertEqual(
            blake2s(b"abc").hex(),
            "508c5e8c327c14e2e1a72ba34eeb452f37458b209ed63a294d999b4c86675982",
        )
        for length in (0, 1, 63, 64, 65, 128, 129):
            msg = bytes(range(256))[:length]
            for dsz in (1, 16, 31, 32):
                for key in (b"", b"k", b"x" * 32):
                    got = blake2s(msg, digest_size=dsz, key=key, salt=b"12345678", person=b"abcdefgh")
                    ref = hashlib.blake2s(msg, digest_size=dsz, key=key, salt=b"12345678", person=b"abcdefgh").digest()
                    self.assertEqual(got, ref)
        st = BLAKE2s(digest_size=32, key=b"secret")
        st.update(b"hello ")
        st.update(b"world")
        self.assertEqual(st.digest(), hashlib.blake2s(b"hello world", digest_size=32, key=b"secret").digest())
        with self.assertRaises(ValueError):
            blake2s(b"abc", digest_size=33)
        with self.assertRaises(ValueError):
            blake2s(b"abc", salt=b"123456789")


if __name__ == "__main__":
    unittest.main()
