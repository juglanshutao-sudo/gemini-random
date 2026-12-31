import unittest
from src.tnetstrings import TNetstringError, dumps, loads, parse_one


class TestTNetstrings(unittest.TestCase):
    def test_roundtrip_all_types(self):
        obj = {
            "active": True,
            "count": -42,
            "empty": None,
            "items": [1, 2.5, "hello", False, {"nested": "ok"}],
            "unicode": "Tokyo-东京",
        }
        wire = dumps(obj)
        self.assertEqual(loads(wire), obj)

    def test_malformed_frames_rejected(self):
        bad = [
            b"01:a,",         # leading zero length
            b"5:abc,",        # truncated
            b"1:x~",          # non-zero null
            b"4:true!extra",  # trailing bytes
            b"3:abc?",        # unknown tag
            b"3:key}",        # odd dict elements
        ]
        for frame in bad:
            with self.assertRaises(TNetstringError):
                loads(frame)

    def test_streaming_concatenated_frames(self):
        stream = dumps("first") + dumps(123) + dumps([True, None])
        v1, off = parse_one(stream, 0)
        v2, off = parse_one(stream, off)
        v3, off = parse_one(stream, off)
        self.assertEqual((v1, v2, v3, off), ("first", 123, [True, None], len(stream)))


if __name__ == "__main__":
    unittest.main()
