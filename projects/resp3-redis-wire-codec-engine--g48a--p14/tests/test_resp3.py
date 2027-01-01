import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from resp3_codec import SimpleString, RespError, encode_resp3, decode_resp3


class TestRESP3(unittest.TestCase):
    def test_roundtrip_all_types(self):
        payload = {
            b"ok": SimpleString("OK"),
            b"nums": [42, -(1 << 70), True, False, None, 3.14],
            b"bin": b"a\r\nb\x00c",
            b"tags": {b"alpha", b"beta"},
        }
        wire = encode_resp3(payload)
        decoded, consumed = decode_resp3(wire)
        self.assertEqual(consumed, len(wire))
        self.assertEqual(decoded, payload)

    def test_r5_strict_syntax_unhashable_and_dos_guards(self):
        for bad in (b":1_000\r\n", b": 1 \r\n", b":+1\r\n", b",NaN\r\n", b"+\xff\r\n", b"%1\r\n*0\r\n:1\r\n", b"~1\r\n*0\r\n"):
            with self.assertRaises(ValueError):
                decode_resp3(bad)
        with self.assertRaises(ValueError):
            decode_resp3(b"*1\r\n" * 40 + b":1\r\n", max_depth=16)


if __name__ == "__main__":
    unittest.main()
