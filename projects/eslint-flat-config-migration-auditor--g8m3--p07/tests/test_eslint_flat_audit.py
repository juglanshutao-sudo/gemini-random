import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from eslint_flat_audit import audit_flat_config_text


def test_v2_ignores_comments_stray_braces_and_deep_language_options():
    clean = """
/* plugins: ["react"] */
export default [
  {
    // stray brace { in comment must not break scanner
    ignores: ["dist/**"],
  },
  {
    files: ["src/**/*.js"],
    languageOptions: {
      ecmaVersion: 2024,
      sourceType: "module",
      globals: {
        window: "readonly",
        document: "readonly",
        fetch: "readonly",
      },
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
  },
];
"""
    assert len(audit_flat_config_text(clean)) == 0

    # Commented-out files: must NOT suppress ESL007
    bad = """
// defineConfig mentioned in comment must not suppress ESL006
export default [
  {
    // files: ["src/**"],
    ignores: ["dist/**"],
    extends: ["eslint:recommended"],
    rules: { "no-console": "warn" },
  },
];
"""
    ids = {f.rule_id for f in audit_flat_config_text(bad)}
    assert {"ESL006", "ESL007"}.issubset(ids), ids
