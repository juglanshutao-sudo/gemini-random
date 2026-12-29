import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cc_sim import run_suite, simulate_cc


class TestCCSim(unittest.TestCase):
    def test_bbr_low_queue_delay_loss_resilience_and_guards(self):
        res = run_suite()
        deep = res["deep_buffer_clean"]
        self.assertLess(deep["bbr"]["avg_queue_delay_ms"], deep["cubic"]["avg_queue_delay_ms"])
        lossy = res["lossy_wireless_1pct"]
        self.assertGreater(lossy["bbr"]["utilization"], lossy["reno"]["utilization"])
        with self.assertRaises(ValueError):
            simulate_cc("bbr", bw_pkts_per_rtt=0.0)
        with self.assertRaises(ValueError):
            simulate_cc("unknown")


if __name__ == "__main__":
    unittest.main()
