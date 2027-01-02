import tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import minigit as mg

class TestMiniGit(unittest.TestCase):
    def test_objects_branches_lca_and_fsck(self):
        with tempfile.TemporaryDirectory() as td:
            repo = mg.MiniGitRepo(Path(td))
            repo.init()
            c1 = repo.commit({"a.txt": b"line1\nline2\n"}, "init")
            repo.create_branch("feat")
            c2 = repo.commit({"a.txt": b"line1\nmain-edit\n"}, "main edit")
            repo.checkout_branch("feat")
            c3 = repo.commit({"a.txt": b"line1\nfeat-edit\n"}, "feat edit")
            self.assertEqual(repo.find_lca(c2, c3), c1)
            chk = repo.fsck()
            self.assertTrue(chk["ok"])
            self.assertGreaterEqual(chk["objects_checked"], 6)

    def test_myers_and_three_way_merge(self):
        base = "a\nb\nc\n"
        ours = "a\nb-ours\nc\n"
        theirs = "a\nb\nc-theirs\n"
        merged, conflict = mg.three_way_merge(base, ours, theirs)
        self.assertFalse(conflict)
        self.assertEqual(merged, "a\nb-ours\nc-theirs\n")

        merged2, conflict2 = mg.three_way_merge(base, "a\nX\nc\n", "a\nY\nc\n")
        self.assertTrue(conflict2)
        self.assertIn("<<<<<<< HEAD", merged2)

if __name__ == "__main__":
    unittest.main()

class TestMiniGitV2(unittest.TestCase):
    def test_asymmetric_dag_lca(self):
        with tempfile.TemporaryDirectory() as td:
            repo = mg.MiniGitRepo(Path(td)); repo.init()
            c0 = repo.commit({"f": b"0"}, "c0")
            c1 = repo.commit({"f": b"1"}, "c1", parents=[c0])
            c2 = repo.commit({"f": b"2"}, "c2", parents=[c1])
            cB = repo.commit({"f": b"B"}, "merge shortcut", parents=[c0, c2])
            cA = repo.commit({"f": b"A"}, "cA", parents=[c1])
            self.assertEqual(repo.find_lca(cA, cB), c1)
