import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from aries_wal import ARIESEngine


class TestARIESWal(unittest.TestCase):
    def test_checkpoint_mid_undo_crash_and_abort(self):
        eng = ARIESEngine({"A": 100, "B": 200, "C": 300})
        eng.update(1, "A", 150)
        eng.commit(1)
        eng.checkpoint()
        eng.update(2, "B", 500)
        eng.update(2, "B", 999)
        eng.steal_flush_page("B")
        eng.update(3, "C", 333)
        eng.abort(3)
        eng.crash()

        # Crash mid-undo after 1 CLR written, then recover completely!
        mid = eng.recover(crash_after_undos=1)
        self.assertTrue(mid["crashed_mid_undo"])
        final = eng.recover()
        self.assertFalse(final["crashed_mid_undo"])
        self.assertEqual(final["final_pages"], {"A": 150, "B": 200, "C": 300})


if __name__ == "__main__":
    unittest.main()
