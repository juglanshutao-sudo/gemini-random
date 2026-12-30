import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from bencode import encode, decode, torrent_info_hash


class TestBencode(unittest.TestCase):
    def test_canonical_roundtrip_and_strict_bep3_rejects(self):
        payload = {b"info": {b"name": b"demo.bin", b"length": 1024}, b"announce": b"https://tracker.example"}
        wire = encode(payload)
        self.assertEqual(decode(wire, strict=True), payload)
        self.assertEqual(len(torrent_info_hash(wire)), 40)
        for bad in (
            b"i-0e", b"i01e", b"i+5e", b"i 5e", b"i5 e", b"i1_0e",
            b"1_0:0123456789", b"01:a",
            b"d1:bi1e1:ai2ee", b"d1:ai1e1:ai2ee",
            b"1:aEXTRA",
            b"l" * 65 + b"e" * 65,
        ):
            with self.assertRaises(ValueError, msg=f"Should reject {bad!r}"):
                decode(bad, strict=True)
        # Key collision str vs bytes in encode
        with self.assertRaises(ValueError):
            encode({b"a": 1, "a": 2})
        # Bool rejected
        with self.assertRaises(TypeError):
            encode(True)


if __name__ == "__main__":
    unittest.main()
