import unittest, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from srt_qc import parse_subtitles, two_point_resync, resolve_overlaps, qc_check, serialize_subtitles

class TestSrtQc(unittest.TestCase):
    def test_overlap_resolution_and_two_point_sync(self):
        raw = "1\n00:00:01,000 --> 00:00:03,000\nHello\n\n2\n00:00:02,900 --> 00:00:05,000\nWorld\n"
        cues = parse_subtitles(raw)
        self.assertTrue(any(i["code"] == "OVERLAP" for i in qc_check(cues)))
        fixed, n = resolve_overlaps(cues, min_gap_ms=40)
        self.assertEqual(n, 1)
        self.assertFalse(any(i["code"] == "OVERLAP" for i in qc_check(fixed)))
        synced, scale, _ = two_point_resync(fixed, 1000, 2000, 5000, 10000)
        self.assertAlmostEqual(scale, 2.0)
        self.assertEqual(synced[0].start_ms, 2000)
        vtt = serialize_subtitles(synced, vtt=True)
        self.assertTrue(vtt.startswith("WEBVTT"))

if __name__ == "__main__":
    unittest.main()

    def test_v2_hourless_vtt_and_negative_drop(self):
        self.assertEqual(srt_qc.parse_ts("01:02.500"), 62500)
        cues = [srt_qc.Cue(1, 500, 1500, "early"), srt_qc.Cue(2, 5000, 7000, "ok")]
        shifted = srt_qc.linear_resync(cues, 1.0, -3000)
        self.assertEqual(len(shifted), 1)
        self.assertEqual(shifted[0].text, "ok")
