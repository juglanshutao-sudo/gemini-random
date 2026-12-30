import unittest
from src.swim import ALIVE, DEAD, SwimCluster


class TestSwimCluster(unittest.TestCase):
    def test_crash_detection_and_gossip_convergence(self):
        cluster = SwimCluster(n_nodes=12, k_indirect=3, suspect_timeout=3, seed=2615)
        cluster.crash_node("node-05")
        for _ in range(40):
            cluster.step()
        for nid, node in cluster.nodes.items():
            if nid == "node-05":
                continue
            self.assertEqual(node.members["node-05"].state, DEAD)

    def test_indirect_ping_req_prevents_false_positive_on_single_broken_link(self):
        cluster = SwimCluster(n_nodes=10, k_indirect=3, suspect_timeout=3, seed=2615)
        # Only direct link between node-00 and node-01 is blocked; indirect peers can still reach node-01
        cluster.block_link("node-00", "node-01")
        for _ in range(25):
            cluster.step()
        for node in cluster.nodes.values():
            self.assertEqual(node.members["node-01"].state, ALIVE)


if __name__ == "__main__":
    unittest.main()
