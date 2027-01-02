import os, sys, math, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from resp3_codec import (
    encode, RESP3StreamParser, SimpleError, BulkError, VerbatimString, PushFrame, AttributedValue, RESP3Error
)


class TestRESP3Codec(unittest.TestCase):
    def test_all_types_roundtrip_byte_by_byte_streaming(self):
        payloads = [
            None, True, False, 42, -999999999999999999999999,
            3.14159, float("inf"), float("-inf"),
            "hello world", SimpleError("ERR bad"), BulkError("SYNTAX invalid"),
            VerbatimString("txt", "some verbatim text"),
            [1, "two", True, None],
            {"alpha": 1, "beta": [2, 3]},
            {"x", "y", "z"},
            PushFrame(["pubsub", "message", "ch1", "hi"]),
            AttributedValue({"ttl": 30}, ["k1", "v1"]),
        ]
        wire = b"".join(encode(p) for p in payloads)
        parser = RESP3StreamParser()
        got = []
        for b in wire:
            parser.feed(bytes([b]))
            got.extend(parser.read_all())
        self.assertEqual(got, payloads)

    def test_security_and_protocol_guards(self):
        with self.assertRaises(RESP3Error):
            encode(SimpleError("ERR bad\r\n+INJECTED"))
        for bad in [b"|-1\r\n+ok\r\n", b"~1\r\n*0\r\n", b":abc\r\n", b"?bad\r\n", b"$999999999\r\n"]:
            p = RESP3StreamParser(max_bulk_len=1024)
            p.feed(bad)
            with self.assertRaises(RESP3Error):
                p.read_all()
        p_depth = RESP3StreamParser(max_depth=4)
        p_depth.feed(b"*1\r\n" * 6 + b":1\r\n")
        with self.assertRaises(RESP3Error):
            p_depth.read_all()


if __name__ == "__main__":
    unittest.main()
