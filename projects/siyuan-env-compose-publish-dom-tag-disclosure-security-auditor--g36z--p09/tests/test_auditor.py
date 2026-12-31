import json, tempfile, unittest
from io import StringIO
from contextlib import redirect_stdout
from pathlib import Path
from src.cli import main
from src.rules import audit_directory

class TestAuditor(unittest.TestCase):
    def setUp(self):
        self.base = Path(__file__).resolve().parent.parent / "samples"

    def test_vulnerable_and_hardened(self):
        buf = StringIO()
        with redirect_stdout(buf):
            rc = main([str(self.base / "vulnerable"), "--format", "sarif", "--fail-on", "high"])
        self.assertEqual(rc, 2)
        with redirect_stdout(StringIO()):
            self.assertEqual(main([str(self.base / "hardened"), "--fail-on", "low"]), 0)

    def test_redteam_v373_and_flow_list_cmd(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "docker-compose.yml").write_text("""services:
  siyuan:
    image: b3log/siyuan:v3.7.3
    command: ["--accessAuthCode", "123456"]
""")
            ids = {f.rule_id for f in audit_directory(Path(td))}
            self.assertIn("SY-002", ids)
            self.assertIn("SY-004", ids)

if __name__ == "__main__":
    unittest.main()
