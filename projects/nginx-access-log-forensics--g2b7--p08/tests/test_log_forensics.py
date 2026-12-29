import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import log_forensics as lf

class TestLogForensics(unittest.TestCase):
    def test_route_normalization_bot_isolation_and_5xx_spike(self):
        lines = [
            '10.0.0.1 - - [29/Dec/2026:10:00:01 +0000] "GET /api/users/12345?x=1 HTTP/1.1" 200 512 "-" "Mozilla/5.0" rt=0.040',
            '10.0.0.2 - - [29/Dec/2026:10:00:02 +0000] "GET /api/users/99999 HTTP/1.1" 502 128 "-" "Mozilla/5.0" rt=0.450',
            '10.0.0.3 - - [29/Dec/2026:10:00:03 +0000] "GET /api/users/55555 HTTP/1.1" 500 128 "-" "Mozilla/5.0" rt=0.520',
            '10.0.0.4 - - [29/Dec/2026:10:00:04 +0000] "GET /api/users/77777 HTTP/1.1" 503 128 "-" "Mozilla/5.0" rt=0.600',
            '192.168.1.9 - - [29/Dec/2026:10:00:05 +0000] "GET /wp-login.php HTTP/1.1" 404 0 "-" "" rt=2.500',
            'MALFORMED LOG LINE HERE',
        ]
        rep = lf.analyze_lines(lines)
        self.assertEqual(rep["parse_errors"], 1)
        self.assertEqual(rep["empty_ua_requests"], 1)
        self.assertEqual(rep["routes"][0]["route"], "/api/users/:id")
        self.assertEqual(rep["routes"][0]["requests"], 4)
        self.assertEqual(len(rep["error_5xx_spikes"]), 1)

if __name__ == "__main__":
    unittest.main()

class TestLogForensicsV2(unittest.TestCase):
    def test_malformed_timestamp_does_not_crash(self):
        rep = lf.analyze_lines(['10.0.0.1 - - [NOT-A-DATE] "GET / HTTP/1.1" 200 10 "-" "Mozilla/5.0"'])
        self.assertEqual(rep["parse_errors"], 1)
        self.assertEqual(rep["parsed_lines"], 0)
