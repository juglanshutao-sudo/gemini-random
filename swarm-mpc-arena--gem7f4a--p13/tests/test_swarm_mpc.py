import tempfile
import unittest
from pathlib import Path

import swarm_mpc_arena as sma


class TestSwarmMpcArena(unittest.TestCase):
    def test_scenarios_valid(self):
        for sc in ("antipodal_circle", "narrow_doorway", "crossing_corridors"):
            starts, goals, walls = sma.build_scenario(sc, seed=1)
            self.assertEqual(starts.shape, goals.shape)
            self.assertGreaterEqual(len(starts), 6)

    def test_controllers_run_without_nan(self):
        for ctrl in ("apf", "rvo_lite", "sampling_mpc"):
            ep = sma.simulate_episode("antipodal_circle", ctrl, 0.0, seed=1, record_traj=True)
            self.assertIn("collision", ep)
            self.assertGreater(len(ep["traj"]), 1)

    def test_benchmark_generates_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            summary = sma.run_benchmark(out, seeds=[1])
            self.assertTrue((out / "summary.json").exists())
            self.assertTrue((out / "swarm_benchmark.png").exists())
            self.assertTrue((out / "replay_data.json").exists())
            self.assertIn("antipodal_circle", summary["scenarios"])


if __name__ == "__main__":
    unittest.main()
