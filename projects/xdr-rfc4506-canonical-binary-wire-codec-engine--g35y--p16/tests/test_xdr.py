import unittest
from src.xdr_codec import XDRError, XDRPacker, XDRUnpacker


class TestXDRCodec(unittest.TestCase):
    def test_roundtrip_all_types(self):
        p = XDRPacker()
        p.pack_int(-123456)
        p.pack_uint(4000000000)
        p.pack_hyper(-9000000000000)
        p.pack_bool(True)
        p.pack_double(3.141592653589793)
        p.pack_opaque(b"abc")  # 3 bytes -> 1 pad byte
        p.pack_string("hello-xdr")
        p.pack_array([10, 20, 30], lambda pk, v: pk.pack_int(v))
        raw = p.get_bytes()
        self.assertEqual(len(raw) % 4, 0)
        u = XDRUnpacker(raw)
        self.assertEqual(u.unpack_int(), -123456)
        self.assertEqual(u.unpack_uint(), 4000000000)
        self.assertEqual(u.unpack_hyper(), -9000000000000)
        self.assertTrue(u.unpack_bool())
        self.assertAlmostEqual(u.unpack_double(), 3.141592653589793)
        self.assertEqual(u.unpack_opaque(), b"abc")
        self.assertEqual(u.unpack_string(), "hello-xdr")
        self.assertEqual(u.unpack_array(lambda up: up.unpack_int()), [10, 20, 30])
        self.assertEqual(u.remaining, 0)

    def test_strict_padding_and_bool_reject(self):
        bad_pad = b"\x00\x00\x00\x01A\x00\x00\xff"
        with self.assertRaises(XDRError):
            XDRUnpacker(bad_pad, strict_padding=True).unpack_opaque()
        with self.assertRaises(XDRError):
            XDRUnpacker(b"\x00\x00\x00\x02").unpack_bool()


if __name__ == "__main__":
    unittest.main()
