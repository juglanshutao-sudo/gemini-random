import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from qp_codec import q_encode_header, qp_decode, qp_encode


class TestQPCodec(unittest.TestCase):
    def test_roundtrip_utf8_and_trailing_space(self):
        payload = "Hello = 世界! Trailing space \r\nSecond line\t\r\n" + ("A" * 110)
        enc = qp_encode(payload.encode("utf-8"))
        for line in enc.split("\r\n"):
            self.assertLessEqual(len(line), 76)
        self.assertEqual(qp_decode(enc).decode("utf-8"), payload)

    def test_strict_rejects_malformed_and_q_header(self):
        with self.assertRaises(ValueError):
            qp_decode("bad=ZZescape", strict=True)
        hdr = q_encode_header("Café 2027")
        self.assertTrue(hdr.startswith("=?utf-8?Q?") and hdr.endswith("?="))
        self.assertIn("_", hdr)


if __name__ == "__main__":
    unittest.main()
