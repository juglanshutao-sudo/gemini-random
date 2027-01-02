import unittest
from src.avro_codec import encode_avro, decode_avro


class TestAvroCodec(unittest.TestCase):
    def test_complex_record_roundtrip(self):
        schema = {
            "type": "record",
            "name": "Telemetry",
            "fields": [
                {"name": "id", "type": "long"},
                {"name": "label", "type": ["null", "string"]},
                {"name": "active", "type": "boolean"},
                {"name": "readings", "type": {"type": "array", "items": "double"}},
                {"name": "meta", "type": {"type": "map", "values": "int"}},
            ],
        }
        rec = {"id": -9876543210, "label": "node-a", "active": True, "readings": [1.5, -2.25], "meta": {"r": -7, "c": 42}}
        blob = encode_avro(schema, rec)
        self.assertEqual(decode_avro(schema, blob), rec)

    def test_r5_strict_typing_and_bounds(self):
        with self.assertRaises(TypeError):
            encode_avro("float", True)
        with self.assertRaises(TypeError):
            encode_avro("float", "3.14")
        # Union ["float", "string"] must pick string for "3.14"
        blob = encode_avro(["float", "string"], "3.14")
        self.assertEqual(decode_avro(["float", "string"], blob), "3.14")
        with self.assertRaises(ValueError):
            decode_avro("int", b"\xff\x00\x99", pos=1)
