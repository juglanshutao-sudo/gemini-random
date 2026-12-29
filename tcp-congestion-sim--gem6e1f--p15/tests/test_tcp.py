import unittest
from tcp_lab import simulate_link


class TestTcpLab(unittest.TestCase):
    def test_vegas_low_queue_and_coexistence_asymmetry(self):
        r = simulate_link(["Reno"], seed=1)
        v = simulate_link(["Vegas"], seed=1)
        self.assertLess(v["mean_queue_pkts"], r["mean_queue_pkts"] * 0.4)
        c = simulate_link(["Reno", "Vegas"], seed=1)
        self.assertGreater(c["shares"][0], c["shares"][1])


if __name__ == "__main__":
    unittest.main()
