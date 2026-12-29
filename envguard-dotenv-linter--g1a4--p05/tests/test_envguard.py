import unittest, tempfile, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from envguard import analyze_project, parse_dotenv

class TestEnvGuard(unittest.TestCase):
    def test_multiline_and_export_preserved_on_fix(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / ".env").write_text('export SHELL_VAR=ok\nJSON_CFG="{\n  \\"a\\": 1\n}"\n', encoding="utf-8")
            (root / ".env.example").write_text('JSON_CFG=CHANGEME\n', encoding="utf-8")
            entries, findings = parse_dotenv(root / ".env")
            self.assertEqual(len(findings), 0)
            self.assertTrue(entries[0]["has_export"])
            res = analyze_project(root, root / ".env", root / ".env.example", fix_example=True)
            self.assertIn("SHELL_VAR", res["added_to_example"])
            self.assertIn("export SHELL_VAR=CHANGEME", (root / ".env.example").read_text())

    def test_secret_and_public_prefix_detection(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / ".env.example").write_text("NEXT_PUBLIC_API_SECRET=AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
            res = analyze_project(root, None, root / ".env.example")
            rules = {f["rule_id"] for f in res["findings"]}
            self.assertIn("PUB001", rules)
            self.assertIn("SEC001", rules)
            self.assertEqual(res["sarif"]["version"], "2.1.0")

if __name__ == "__main__":
    unittest.main()

    def test_v2_quoted_inline_comment_and_roundtrip_export(self):
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as td:
            f = pathlib.Path(td) / ".env"
            f.write_text('export API_URL="https://a.example/x#frag" # inline note\nexport CERT="LINE1\nLINE2"\n', encoding="utf-8")
            entries, findings = envguard.parse_env_file(f)
            self.assertEqual([x.rule_id for x in findings if x.rule_id == "SYN003"], [])
            self.assertEqual(entries[0].value, "https://a.example/x#frag")
            self.assertTrue(entries[0].has_export)
            rebuilt = envguard.rewrite_env_preserving_export(entries)
            self.assertIn('export API_URL="https://a.example/x#frag"', rebuilt)
            self.assertIn('export CERT="LINE1\nLINE2"', rebuilt)
