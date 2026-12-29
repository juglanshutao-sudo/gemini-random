import unittest
from cliff_lab import env_step, START, GOAL, run_agent


class TestCliffLab(unittest.TestCase):
    def test_cliff_and_goal_transitions(self):
        ns, r, done = env_step(START, 3)  # Right into cliff (3,1)
        self.assertEqual(ns, START)
        self.assertEqual(r, -100.0)
        self.assertFalse(done)
        ns2, r2, done2 = env_step((2, 11), 1)  # Down into GOAL
        self.assertEqual(ns2, GOAL)
        self.assertTrue(done2)

    def test_expected_sarsa_converges_cleanly(self):
        rets, _ = run_agent("ExpectedSARSA", alpha=0.5, episodes=250, eps=0.1, seed=1)
        self.assertGreater(float(rets[-50:].mean()), -35.0)


if __name__ == "__main__":
    unittest.main()
