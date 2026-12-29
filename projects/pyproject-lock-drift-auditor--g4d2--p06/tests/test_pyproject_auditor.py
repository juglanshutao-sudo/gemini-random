import sys, pathlib, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from pyproject_auditor import audit_project


class TestPyprojectAuditor(unittest.TestCase):
    def test_detects_python_version_and_pep735_lock_drift(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td)
            (p / ".python-version").write_text("3.10.12\n", encoding="utf-8")
            (p / "pyproject.toml").write_text(
                '[project]\nname = "demo"\nrequires-python = ">=3.11"\ndependencies = ["httpx>=0.27"]\n'
                '[dependency-groups]\ndev = ["pytest>=8.0"]\n',
                encoding="utf-8",
            )
            (p / "uv.lock").write_text(
                'requires-python = ">=3.12"\n'
                '[[package]]\nname = "httpx"\nversion = "0.26.0"\n',
                encoding="utf-8",
            )
            rules = {f["rule"] for f in audit_project(p)}
            self.assertIn("PY-VERSION-DRIFT", rules)
            self.assertIn("LOCK-PYTHON-MISMATCH", rules)
            self.assertIn("LOCK-VERSION-DRIFT", rules)
            self.assertIn("LOCK-MISSING-DEP", rules)


if __name__ == "__main__":
    unittest.main()
