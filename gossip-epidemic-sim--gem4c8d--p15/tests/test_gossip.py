import unittest
from gossip_lab import simulate_gossip


class TestGossipLab(unittest.TestCase):
    def test_push_pull_faster_than_push(self):
        p = [simulate_gossip(128, "push", 0.0, s)["rounds"] for s in range(1, 6)]
        pp = [simulate_gossip(128, "push_pull", 0.0, s)["rounds"] for s in range(1, 6)]
        self.assertLess(sum(pp), sum(p))


if __name__ == "__main__":
    unittest.main()
