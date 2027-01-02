import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import ics_auditor as ia

class TestIcsAuditor(unittest.TestCase):
    def test_dst_gap_exdate_and_clash_detection(self):
        ics = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:standup-1
SUMMARY:Daily Standup
DTSTART;TZID=America/New_York:20260307T023000
DTEND;TZID=America/New_York:20260307T030000
RRULE:FREQ=DAILY;COUNT=4
EXDATE;TZID=America/New_York:20260309T023000
END:VEVENT
BEGIN:VEVENT
UID:overlap-1
SUMMARY:Incident Sync
DTSTART;TZID=America/New_York:20260307T024500
DTEND;TZID=America/New_York:20260307T031500
END:VEVENT
END:VCALENDAR
"""
        rep = ia.audit_ics(ics)
        codes = {w["code"] for w in rep["warnings"]}
        self.assertIn("ICS_NONEXISTENT_DST_GAP", codes)
        self.assertIn("ICS_MISSING_VTIMEZONE", codes)
        self.assertGreaterEqual(rep["clash_count"], 1)
        self.assertEqual(rep["events_expanded"], 4)  # 4 - 1 EXDATE + 1 single event

if __name__ == "__main__":
    unittest.main()
