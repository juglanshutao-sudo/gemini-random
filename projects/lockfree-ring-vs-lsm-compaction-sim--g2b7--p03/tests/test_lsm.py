import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import lsm_sim as ls

class TestLSMSim(unittest.TestCase):
    def test_tiered_waf_below_leveled_and_monkey_improves_zero_raf(self):
        keys = ls.generate_workload("uniform_write", 6000, seed=7)
        sample = keys[-100:]
        sim_t_u = ls.LSMCompactionSim("tiered", bloom_mode="uniform")
        sim_t_m = ls.LSMCompactionSim("tiered", bloom_mode="monkey")
        sim_l_u = ls.LSMCompactionSim("rocksdb_hybrid", bloom_mode="uniform")
        for k in keys:
            sim_t_u.put(k); sim_t_m.put(k); sim_l_u.put(k)
        mt_u, mt_m, ml_u = sim_t_u.metrics(sample), sim_t_m.metrics(sample), sim_l_u.metrics(sample)
        self.assertLess(mt_u["waf"], ml_u["waf"])
        self.assertLess(mt_m["zero_lookup_raf"], mt_u["zero_lookup_raf"])
        self.assertGreaterEqual(mt_u["peak_temp_saf"], mt_u["steady_saf"])

if __name__ == "__main__":
    unittest.main()
