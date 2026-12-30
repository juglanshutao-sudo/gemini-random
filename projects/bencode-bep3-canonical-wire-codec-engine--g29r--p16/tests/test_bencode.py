import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from bencode import decode, encode, torrent_info_hash

class TestBencode(unittest.TestCase):
    def test_canonical_roundtrip_and_strict_rejects(self):
        payload = {b"announce": b"https://tracker.example/announce", b"info": {b"length": 1024, b"name": b"demo.bin"}}
        raw = encode(payload)
        self.assertEqual(decode(raw), payload)
        self.assertEqual(len(torrent_info_hash(raw)), 40)
        for bad in (b"i-0e", b"i03e", b"d1:bi1e1:ai2ee", b"5:abc"):
            with self.assertRaises(ValueError):
                decode(bad, strict=True)

if __name__ == "__main__":
    unittest.main()
