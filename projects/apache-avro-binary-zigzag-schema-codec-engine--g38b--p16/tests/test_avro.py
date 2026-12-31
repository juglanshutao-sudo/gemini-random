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

    def test_bool_not_int_and_overlong_rejected(self):
        with self.assertRaises(TypeError):
            encode_avro("int", True)
        with self.assertRaises(ValueError):
            decode_avro("int", b"\x80\x00")
