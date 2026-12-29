import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from dotenv_guard import parse_dotenv, compare_schema


class TestDotenvGuardV2(unittest.TestCase):
    def test_wrapped_real_tokens_still_trigger_sec001(self):
        txt = "AWS_KEY=${AKIAIOSFODNN7EXAMPLE}\nTOKEN=<ghp_1234567890abcdefghijklmnopqrstuvwx>\n"
        _, issues = parse_dotenv(txt, ".env")
        sec1 = [i for i in issues if i.code == "SEC001"]
        self.assertEqual(len(sec1), 2)

    def test_inline_comment_stripped_before_entropy_check(self):
        txt = "API_KEY=demo_key # rotate this weekly for prod\n"
        _, issues = parse_dotenv(txt, ".env")
        codes = [i.code for i in issues]
        self.assertIn("ENV003", codes)
        self.assertNotIn("SEC002", codes)


if __name__ == "__main__":
    unittest.main()
