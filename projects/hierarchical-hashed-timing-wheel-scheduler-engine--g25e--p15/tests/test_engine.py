import random
import unittest
from src.engine import HierarchicalTimingWheel


class TestHierarchicalTimingWheel(unittest.TestCase):
    def test_exact_firing_across_cascade_levels(self):
        tw = HierarchicalTimingWheel(wheel_sizes=(8, 8, 8))
        fired = []
        delays = [0, 1, 7, 8, 9, 63, 64, 65, 200, 511, 600]
        for d in delays:
            tw.schedule(d, lambda tick, expected=d: fired.append((expected, tick)))

        tw.tick(650)
        self.assertEqual(len(fired), len(delays))
        for expected, actual in fired:
            self.assertEqual(actual, expected)
        self.assertEqual(tw.active_count, 0)

    def test_cancel_and_periodic_timers(self):
        tw = HierarchicalTimingWheel(wheel_sizes=(16, 16))
        log = []
        t1 = tw.schedule(5, lambda tick: log.append(("cancelled", tick)))
        self.assertTrue(tw.cancel(t1))
        self.assertFalse(tw.cancel(t1))

        t2 = tw.schedule(3, lambda tick: log.append(("periodic", tick)), interval=4)
        tw.tick(16)
        self.assertEqual(log, [("periodic", 3), ("periodic", 7), ("periodic", 11), ("periodic", 15)])
        self.assertTrue(tw.cancel(t2))

    def test_randomized_equivalence_with_reference_schedule(self):
        rng = random.Random(42)
        tw = HierarchicalTimingWheel(wheel_sizes=(16, 16, 16))
        expected_at = {}
        actual_at = {}
        for i in range(200):
            d = rng.randint(0, 1200)
            expected_at.setdefault(d, []).append(i)
            tw.schedule(d, lambda tick, idx=i: actual_at.setdefault(tick, []).append(idx))
        tw.tick(1250)
        self.assertEqual(sorted(expected_at.keys()), sorted(actual_at.keys()))
        for tick in expected_at:
            self.assertEqual(sorted(expected_at[tick]), sorted(actual_at[tick]))


    def test_periodic_self_cancel_and_reentrant_zero_delay(self):
        tw = HierarchicalTimingWheel(wheel_sizes=(8, 8))
        ticks = []
        holder = {}

        def self_cancelling(t):
            ticks.append(t)
            if len(ticks) == 2:
                self.assertTrue(tw.cancel(holder["id"]))

        holder["id"] = tw.schedule(2, self_cancelling, interval=3)
        reentrant_fired = []
        tw.schedule(4, lambda t: tw.schedule(0, lambda t2: reentrant_fired.append(t2)))
        tw.tick(20)
        self.assertEqual(ticks, [2, 5])
        self.assertEqual(reentrant_fired, [4])
        self.assertEqual(tw.active_count, 0)


if __name__ == "__main__":
    unittest.main()
