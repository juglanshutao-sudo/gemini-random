import struct, unittest
from src.xdr_codec import XDRError, XDRPacker, XDRUnpacker


class TestXDRCodec(unittest.TestCase):
    def test_roundtrip_and_canonical_neg_zero(self):
        p = XDRPacker()
        p.pack_int(-123456); p.pack_uint(4000000000); p.pack_hyper(-9000000000000); p.pack_uhyper(18000000000000)
        p.pack_bool(True); p.pack_float(1.5); p.pack_double(-0.0); p.pack_opaque(b"abc"); p.pack_string("hello-xdr")
        raw = p.get_bytes()
        u = XDRUnpacker(raw)
        self.assertEqual(u.unpack_int(), -123456)
        self.assertEqual(u.unpack_uint(), 4000000000)
        self.assertEqual(u.unpack_hyper(), -9000000000000)
        self.assertEqual(u.unpack_uhyper(), 18000000000000)
        self.assertTrue(u.unpack_bool())
        self.assertAlmostEqual(u.unpack_float(), 1.5)
        self.assertEqual(u.unpack_double(), 0.0)
        self.assertEqual(u.unpack_opaque(), b"abc")
        self.assertEqual(u.unpack_string(), "hello-xdr")
        u.expect_eof()
        # Verify -0.0 canonicalized to +0.0 bytes
        p0, p1 = XDRPacker(), XDRPacker()
        p0.pack_double(0.0); p1.pack_double(-0.0)
        self.assertEqual(p0.get_bytes(), p1.get_bytes())

    def test_r5_strict_nan_padding_and_eof(self):
        with self.assertRaises(XDRError):
            XDRUnpacker(struct.pack(">d", float("nan"))).unpack_double()
        with self.assertRaises(XDRError):
            XDRUnpacker(b"\x00\x00\x00\x01A\x00\x00\xff").unpack_opaque()
        u = XDRUnpacker(b"\x00\x00\x00\x01\xde\xad\xbe\xef")
        self.assertEqual(u.unpack_int(), 1)
        with self.assertRaises(XDRError):
            u.expect_eof()


if __name__ == "__main__":
    unittest.main()
