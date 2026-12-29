import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from eslint_flat_audit import audit_directory, audit_flat_config_text

BAD_FLAT = """
export default [
  {
    root: true,
    env: { browser: true },
    plugins: ["react", "@typescript-eslint"],
    extends: ["eslint:recommended"],
    overrides: [{ files: ["*.ts"] }],
    parserOptions: { ecmaVersion: 2022 },
  },
  {
    ignores: ["dist", "build/**"],
    rules: { "no-console": "warn" },
  }
];
"""

GOOD_FLAT = """
import js from "@eslint/js";
import globals from "globals";

export default [
  { ignores: ["dist/**", "**/coverage/**"] },
  js.configs.recommended,
  {
    files: ["src/**/*.js"],
    languageOptions: {
      globals: globals.browser,
      parserOptions: { ecmaVersion: 2024 },
    },
    rules: { "no-unused-vars": "error" },
  },
];
"""


def test_detects_all_flat_config_pitfalls():
    findings = audit_flat_config_text(BAD_FLAT)
    ids = {f.rule_id for f in findings}
    for exp in ("ESL001", "ESL002", "ESL003", "ESL004", "ESL005", "ESL006", "ESL007", "ESL008"):
        assert exp in ids, f"Missing {exp} in {ids}"


def test_clean_flat_config_and_directory_coexistence():
    assert len(audit_flat_config_text(GOOD_FLAT)) == 0
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "eslint.config.mjs"), "w") as f:
            f.write(GOOD_FLAT)
        with open(os.path.join(d, ".eslintignore"), "w") as f:
            f.write("dist/\n")
        with open(os.path.join(d, "package.json"), "w") as f:
            f.write('{"scripts": {"lint": "eslint --ext .ts,.tsx src"}}')
        res = audit_directory(d)
        ids = {f["rule_id"] for f in res["findings"]}
        assert "ESL009" in ids and "ESL011" in ids
