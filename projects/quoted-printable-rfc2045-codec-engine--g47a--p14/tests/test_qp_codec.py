import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from qp_codec import q_encode_header, qp_decode, qp_encode


class TestQPCodec(unittest.TestCase):
    def test_roundtrip_utf8_and_bare_lf_binary(self):
        for payload in (
            "Hello = 世界! Trailing space \r\nSecond line\t\r\n" + ("A" * 110),
            "bare\nlinefeed\t\npreserved",
        ):
            raw = payload.encode("utf-8")
            enc = qp_encode(raw)
            for line in enc.split("\r\n"):
                self.assertLessEqual(len(line), 76)
            self.assertEqual(qp_decode(enc), raw)

    def test_r5_strict_hex_and_rfc2047_split(self):
        for bad in ("bad=ZZ", "=+1", "= 1", "=1 ", "=\rD", "=\n"):
            with self.assertRaises(ValueError):
                qp_decode(bad, strict=True)
        hdr = q_encode_header("A" * 100)
        for word in hdr.split("\r\n "):
            self.assertLessEqual(len(word), 75)


if __name__ == "__main__":
    unittest.main()
