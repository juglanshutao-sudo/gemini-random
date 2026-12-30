import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from editor_buffers import GapBuffer, PieceTable, RopeBuffer


class TestEditorBuffers(unittest.TestCase):
    def test_randomized_equivalence(self):
        rng = random.Random(2026)
        init = "Hello, World! Autonomous Lab Buffer Test."
        ref = init
        bufs = [GapBuffer(init), PieceTable(init), RopeBuffer(init)]
        for _ in range(150):
            if rng.random() < 0.65 or len(ref) == 0:
                pos = rng.randint(0, len(ref))
                s = "".join(rng.choices("abcdefXYZ0123 ", k=rng.randint(1, 8)))
                ref = ref[:pos] + s + ref[pos:]
                for b in bufs:
                    b.insert(pos, s)
            else:
                pos = rng.randint(0, len(ref) - 1)
                ln = rng.randint(1, min(6, len(ref) - pos))
                ref = ref[:pos] + ref[pos + ln:]
                for b in bufs:
                    b.delete(pos, ln)
            for b in bufs:
                self.assertEqual(len(b), len(ref))
                self.assertEqual(b.get_text(), ref)


if __name__ == "__main__":
    unittest.main()
