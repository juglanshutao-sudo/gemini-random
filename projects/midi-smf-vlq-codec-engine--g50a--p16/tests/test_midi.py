import unittest
from src.midi_codec import encode_vlq, decode_vlq, encode_smf, decode_smf


class TestMIDICodec(unittest.TestCase):
    def test_vlq_roundtrip(self):
        for v in (0, 127, 128, 16383, 16384, 2097151, 0x0FFFFFFF):
            enc = encode_vlq(v)
            dec, pos = decode_vlq(enc, 0)
            self.assertEqual(dec, v)
            self.assertEqual(pos, len(enc))

    def test_smf_roundtrip_and_running_status(self):
        tracks = [[
            {"delta": 0, "type": "meta", "meta_type": 0x51, "data": b"\x07\xa1\x20"},
            {"delta": 0, "type": "note_on", "channel": 0, "note": 60, "velocity": 100},
            {"delta": 480, "type": "note_off", "channel": 0, "note": 60, "velocity": 0},
        ]]
        blob = encode_smf(tracks, ppq=480)
        parsed = decode_smf(blob)
        self.assertEqual(parsed["format"], 0)
        self.assertEqual(parsed["ppq"], 480)
        self.assertEqual(parsed["tracks"][0][1]["note"], 60)
        self.assertEqual(parsed["tracks"][0][2]["delta"], 480)

        # Running status test: two consecutive note_on events sharing 0x90
        rs_trk = b"\x00\x90\x3c\x64\x10\x40\x50\x00\xff\x2f\x00"
        rs_blob = b"MThd\x00\x00\x00\x06\x00\x00\x00\x01\x01\xe0MTrk" + len(rs_trk).to_bytes(4, "big") + rs_trk
        rs_parsed = decode_smf(rs_blob)
        self.assertEqual(rs_parsed["tracks"][0][1]["note"], 0x40)
        self.assertEqual(rs_parsed["tracks"][0][1]["velocity"], 0x50)


if __name__ == "__main__":
    unittest.main()
