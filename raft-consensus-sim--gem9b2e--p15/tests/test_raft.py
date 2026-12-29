import unittest
from raft_sim import RaftClusterSim, run_benchmark


class TestRaftSim(unittest.TestCase):
    def test_healthy_commits_and_safety(self):
        res = RaftClusterSim(n_nodes=5, pre_vote=True, seed=1).run("healthy", total_ticks=240)
        self.assertEqual(res["election_safety_violations"], 0)
        self.assertEqual(res["log_matching_violations"], 0)
        self.assertGreater(res["committed_cmds"], 5)

    def test_prevote_prevents_partition_term_storm(self):
        no_pv = RaftClusterSim(n_nodes=5, pre_vote=False, seed=2).run("minority_partition_heal", total_ticks=320)
        with_pv = RaftClusterSim(n_nodes=5, pre_vote=True, seed=2).run("minority_partition_heal", total_ticks=320)
        self.assertEqual(no_pv["election_safety_violations"], 0)
        self.assertEqual(with_pv["election_safety_violations"], 0)
        self.assertLess(with_pv["max_term"], no_pv["max_term"])
        self.assertEqual(with_pv["leader_disruptions"], 0)

    def test_quick_benchmark_zero_violations(self):
        res = run_benchmark(seeds=[1, 2], total_ticks=260)
        self.assertEqual(res["hypothesis_check"]["total_safety_violations_all_runs"], 0)


if __name__ == "__main__":
    unittest.main()
