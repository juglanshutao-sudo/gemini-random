import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from raft_sim import RaftCluster, LogEntry, run_demo


class TestRaftPartitionSimV2(unittest.TestCase):
    def test_stale_suffix_truncated_even_when_entries_empty(self):
        c = RaftCluster(3, seed=1)
        ldr, flw = c.nodes[0], c.nodes[1]
        ldr.state = "LEADER"; ldr.current_term = 2
        ldr.log = [LogEntry(1, "a")]
        ldr.next_index = {1: 2, 2: 2}; ldr.match_index = {1: 0, 2: 0}
        flw.current_term = 2
        flw.log = [LogEntry(1, "a"), LogEntry(1, "stale_uncommitted")]
        c._replicate(ldr)
        self.assertEqual(flw.last_log_index(), 1, "Stale uncommitted suffix must be truncated on heartbeat")
        self.assertEqual(ldr.match_index[1], 1, "match_index must never exceed leader.last_log_index()")

    def test_partition_and_heal_invariants(self):
        res = run_demo()
        self.assertTrue(res["election_safety"])
        self.assertTrue(res["state_machine_safety"])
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
