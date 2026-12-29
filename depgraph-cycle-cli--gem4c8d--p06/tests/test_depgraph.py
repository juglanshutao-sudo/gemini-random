import tempfile
import unittest
from pathlib import Path
from depgraph import analyze


class TestDepGraph(unittest.TestCase):
    def test_detects_circular_dependency(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.py").write_text("import b\n", encoding="utf-8")
            (root / "b.py").write_text("import c\n", encoding="utf-8")
            (root / "c.py").write_text("import a\n", encoding="utf-8")
            rep = analyze(root)
            self.assertEqual(rep["status"], "FAIL")
            self.assertEqual(rep["cycles"], [["a", "b", "c"]])

    def test_detects_relative_and_package_init_cycles(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text("from . import b\n", encoding="utf-8")
            (pkg / "b.py").write_text("from .a import foo\n", encoding="utf-8")
            rep = analyze(root)
            self.assertEqual(rep["status"], "FAIL")
            self.assertIn(["pkg.a", "pkg.b"], rep["cycles"])

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "p1").mkdir()
            (root / "p2").mkdir()
            (root / "p1" / "__init__.py").write_text("import p2\n", encoding="utf-8")
            (root / "p2" / "__init__.py").write_text("import p1\n", encoding="utf-8")
            rep = analyze(root)
            self.assertEqual(rep["status"], "FAIL")
            self.assertIn(["p1", "p2"], rep["cycles"])

    def test_clean_dag_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "app.py").write_text("import service\n", encoding="utf-8")
            (root / "service.py").write_text("import repo\n", encoding="utf-8")
            (root / "repo.py").write_text("x = 1\n", encoding="utf-8")
            rep = analyze(root)
            self.assertEqual(rep["status"], "PASS")
            self.assertEqual(rep["cycle_count"], 0)


if __name__ == "__main__":
    unittest.main()
