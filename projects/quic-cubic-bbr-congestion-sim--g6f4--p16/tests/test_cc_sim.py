import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cc_sim import run_suite, simulate_cc


class TestCCSim(unittest.TestCase):
    def test_bbr_low_queue_delay_and_loss_resilience(self):
        res = run_suite()
        deep = res["deep_buffer_clean"]
        self.assertLess(deep["bbr"]["avg_queue_delay_ms"], deep["cubic"]["avg_queue_delay_ms"])
        lossy = res["lossy_wireless_1pct"]
        self.assertGreater(lossy["bbr"]["utilization"], lossy["reno"]["utilization"])


if __name__ == "__main__":
    unittest.main()
