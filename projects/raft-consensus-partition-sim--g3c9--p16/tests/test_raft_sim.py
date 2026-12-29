import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from raft_sim import RaftCluster, run_demo


class TestRaftPartitionSim(unittest.TestCase):
    def test_partition_and_heal_invariants(self):
        res = run_demo()
        self.assertTrue(res["election_safety"])
        self.assertTrue(res["state_machine_safety"])
        # All 5 nodes must converge to commit all 3 commands after heal
        self.assertTrue(all(v == 3 for v in res["commit_indices"].values()))

    def test_prevote_prevents_minority_term_inflation(self):
        c_pre = RaftCluster(5, seed=7, use_prevote=True)
        c_no = RaftCluster(5, seed=7, use_prevote=False)
        for _ in range(35):
            c_pre.step(); c_no.step()
        c_pre.set_partition([{0, 1}, {2, 3, 4}])
        c_no.set_partition([{0, 1}, {2, 3, 4}])
        for _ in range(80):
            c_pre.step(); c_no.step()
        self.assertLess(max(c_pre.nodes[0].current_term, c_pre.nodes[1].current_term),
                        max(c_no.nodes[0].current_term, c_no.nodes[1].current_term))


if __name__ == "__main__":
    unittest.main()
