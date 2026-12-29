import unittest
from lb_lab import simulate_cluster

class TestLbLab(unittest.TestCase):
    def test_jsq2_beats_random_under_heavy_tail(self):
        r_rand = simulate_cluster("random", n_jobs=5000, seed=7)
        r_p2c = simulate_cluster("jsq2", n_jobs=5000, seed=7)
        self.assertLess(r_p2c["p99"], r_rand["p99"])
