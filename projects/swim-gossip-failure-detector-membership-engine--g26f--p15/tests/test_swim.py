import unittest
from src.swim import ALIVE, DEAD, SUSPECT, SwimCluster


class TestSwimClusterV2(unittest.TestCase):
    def test_crash_detection_and_gossip_convergence(self):
        cluster = SwimCluster(n_nodes=12, k_indirect=3, suspect_timeout=3, seed=2615)
        cluster.crash_node("node-05")
        for _ in range(40):
            cluster.step()
        for nid, node in cluster.nodes.items():
            if nid != "node-05":
                self.assertEqual(node.members["node-05"].state, DEAD)

    def test_indirect_ping_req_and_self_refutation(self):
        cluster = SwimCluster(n_nodes=10, k_indirect=3, suspect_timeout=3, seed=2615)
        cluster.block_link("node-00", "node-01")
        for _ in range(25):
            cluster.step()
        for node in cluster.nodes.values():
            self.assertEqual(node.members["node-01"].state, ALIVE)

        # Direct self-refutation test: suspecting alive node-00 bumps incarnation and enqueues ALIVE
        n0 = cluster.nodes["node-00"]
        prev_inc = n0.incarnation
        n0.apply_gossip([("node-00", SUSPECT, prev_inc)], tick=30)
        self.assertEqual(n0.incarnation, prev_inc + 1)
        self.assertEqual(n0.members["node-00"].state, ALIVE)


if __name__ == "__main__":
    unittest.main()
