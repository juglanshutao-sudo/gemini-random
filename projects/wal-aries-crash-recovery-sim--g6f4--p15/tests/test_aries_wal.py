import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from aries_wal import ARIESEngine


class TestARIESWal(unittest.TestCase):
    def test_steal_noforce_and_idempotent_double_crash(self):
        eng = ARIESEngine({"A": 100, "B": 200})
        eng.update(1, "A", 150)
        eng.commit(1)
        eng.update(2, "B", 999)
        eng.steal_flush_page("B")
        eng.crash()
        s1 = eng.recover()
        self.assertEqual(s1["final_pages"], {"A": 150, "B": 200})
        # Crash again immediately after recovery: idempotent!
        eng.crash()
        s2 = eng.recover()
        self.assertEqual(s2["final_pages"], {"A": 150, "B": 200})


if __name__ == "__main__":
    unittest.main()
