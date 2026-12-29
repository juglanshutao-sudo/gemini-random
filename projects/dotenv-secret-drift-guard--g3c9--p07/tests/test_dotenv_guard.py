import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from dotenv_guard import parse_dotenv, compare_schema


ENV_SAMPLE = """
APP_NAME=my app # unquoted
API_KEY=sk-proj-9aBcDeFgHiJkLmNoPqRsTuVwXyZ123456
API_KEY=duplicate_val
CUSTOM_SECRET=9xK2mP7qR4vW8zB1nC5tY3hJ6fL0
EXTRA_KEY=hello
"""

EXAMPLE_SAMPLE = """
APP_NAME=your_app_name
API_KEY=your_api_key_here
DB_URL=postgres://localhost/app
"""


class TestDotenvGuard(unittest.TestCase):
    def test_detects_secrets_duplicates_drift_and_redacts(self):
        env_entries, issues = parse_dotenv(ENV_SAMPLE, ".env")
        ex_entries, ex_issues = parse_dotenv(EXAMPLE_SAMPLE, ".env.example")
        self.assertEqual(ex_issues, [])  # placeholders must not trigger false positives
        issues.extend(compare_schema(env_entries, ex_entries, ".env", ".env.example"))

        codes = {i.code for i in issues}
        self.assertTrue({"ENV002", "ENV003", "SEC001", "SEC002", "DRIFT001", "DRIFT002"}.issubset(codes))
        # Ensure raw secret never leaks in messages or redacted samples
        for i in issues:
            self.assertNotIn("9aBcDeFgHiJkLmNoPqRsTuVwXyZ123456", i.message)
            if i.redacted_sample:
                self.assertIn("***", i.redacted_sample)


if __name__ == "__main__":
    unittest.main()
