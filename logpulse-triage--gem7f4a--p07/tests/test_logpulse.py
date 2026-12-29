import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logpulse

class TestLogPulse(unittest.TestCase):
    def test_drain_clustering_and_burst_detection(self):
        lines = []
        for m in range(10, 16):
            for i in range(10):
                lines.append(f'{{"ts":"2026-12-30T01:{m:02d}:05Z","level":"INFO","msg":"Served user 10.0.0.{i} latency=18ms","latency_ms":18}}')
        # Inject error + latency spike at minute 15
        for i in range(8):
            lines.append(f'{{"ts":"2026-12-30T01:15:30Z","level":"ERROR","msg":"DB timeout on shard {i} after 420ms","latency_ms":420}}')
        res = logpulse.analyze_logs(lines)
        self.assertEqual(res["total_lines"], 68)
        self.assertLessEqual(res["template_count"], 3)
        types = {a["type"] for a in res["anomalies"]}
        self.assertIn("error_burst", types)
        self.assertIn("latency_p95_spike", types)

if __name__ == "__main__":
    unittest.main()
