import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from msgpack_codec import dumps, loads, ExtType, Timestamp

class TestMsgPack(unittest.TestCase):
    def test_roundtrip_primitives_containers_ext_and_timestamps(self):
        payload = {
            "nil": None,
            "bools": [True, False],
            "ints": [-999999999999, -33, -32, -1, 0, 127, 128, 65536, 2**40],
            "float": 3.1415926535,
            "bin": b"\x00\xffhello",
            "ext": ExtType(42, b"custom"),
            "ts32": Timestamp(1700000000, 0),
            "ts64": Timestamp(1700000000, 123456789),
            "ts96": Timestamp(-100, 500),
        }
        wire = dumps(payload)
        self.assertEqual(loads(wire), payload)

    def test_rejects_reserved_0xc1_and_trailing(self):
        with self.assertRaises(ValueError):
            loads(b"\xc1")
        with self.assertRaises(ValueError):
            loads(b"\x01\x02")

if __name__ == "__main__":
    unittest.main()
