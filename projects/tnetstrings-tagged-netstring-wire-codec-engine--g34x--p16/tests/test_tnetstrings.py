import unittest
from src.tnetstrings import TNetstringError, dumps, loads, parse_one


class TestTNetstrings(unittest.TestCase):
    def test_roundtrip_all_types(self):
        obj = {"active": True, "count": -42, "empty": None, "items": [1, 2.5, "hello", False, {"nested": "ok"}], "unicode": "Tokyo-东京"}
        self.assertEqual(loads(dumps(obj)), obj)

    def test_r5_canonical_and_security_regressions(self):
        bad = [
            b"01:a,", b"5:abc,", b"1:x~", b"4:true!extra", b"3:abc?", b"3:key}",
            b"2:00#", b"3:007#", b"2:+5#", b"2:-0#", b"3:1_0#", b"2: 1#", b"3:1_0^",
            b"16:1:a,1:1#1:a,1:2#}",   # duplicate key
            b"16:1:b,1:1#1:a,1:2#}",   # unsorted keys in strict mode
            b"2:\xff\xfe,",            # invalid UTF-8
        ]
        for frame in bad:
            with self.assertRaises(TNetstringError, msg=f"Should reject {frame!r}"):
                loads(frame)
        # Mixed str/bytes keys with collision raises TNetstringError
        with self.assertRaises(TNetstringError):
            dumps({"a": 1, b"a": 2})

    def test_streaming_concatenated_frames(self):
        stream = dumps("first") + dumps(123) + dumps([True, None])
        v1, off = parse_one(stream, 0)
        v2, off = parse_one(stream, off)
        v3, off = parse_one(stream, off)
        self.assertEqual((v1, v2, v3, off), ("first", 123, [True, None], len(stream)))


if __name__ == "__main__":
    unittest.main()
