import sys, pathlib, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from pyproject_auditor import audit_project, satisfies_specifier


class TestPyprojectAuditorV2(unittest.TestCase):
    def test_compatible_release_tilde_eq(self):
        self.assertTrue(satisfies_specifier("1.4.9", "~=1.4.2"))
        self.assertFalse(satisfies_specifier("1.5.0", "~=1.4.2"))
        self.assertFalse(satisfies_specifier("1.4.1", "~=1.4.2"))

    def test_blank_python_version_and_requirements_extras(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td)
            (p / ".python-version").write_text("   \n", encoding="utf-8")
            (p / "pyproject.toml").write_text('[project]\nname="a"\ndependencies=["requests~=2.31.0"]\n', encoding="utf-8")
            (p / "requirements.txt").write_text("requests[security]==2.31.5 ; python_version >= '3.10'\n", encoding="utf-8")
            self.assertEqual(audit_project(p), [])


if __name__ == "__main__":
    unittest.main()
