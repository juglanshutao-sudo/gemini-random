import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from sql_lock_linter import lint_sql


UNSAFE_MIGRATION = """
CREATE INDEX idx_users_email ON users(email);
ALTER TABLE users ADD COLUMN status text NOT NULL;
ALTER TABLE users ALTER COLUMN age TYPE bigint;
ALTER TABLE orders ADD CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id);
DO $$
BEGIN
  DROP INDEX idx_old_orders;
END $$;
"""

SAFE_MIGRATION = """
SET lock_timeout = '3s';
CREATE INDEX CONCURRENTLY idx_users_email ON users(email);
ALTER TABLE orders ADD CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id) NOT VALID;
"""


class TestSQLLockLinter(unittest.TestCase):
    def test_detects_lock_hazards_and_do_block(self):
        findings = lint_sql(UNSAFE_MIGRATION)
        rules = {f.rule_id for f in findings}
        self.assertTrue({"SQL001", "SQL002", "SQL003", "SQL004", "SQL005", "SQL006"}.issubset(rules))

    def test_concurrently_inside_transaction_flagged(self):
        findings = lint_sql("CREATE INDEX CONCURRENTLY idx_a ON t(a);", assume_in_transaction=True)
        self.assertEqual([f.rule_id for f in findings], ["SQL001T"])

    def test_safe_migration_passes(self):
        findings = lint_sql(SAFE_MIGRATION)
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
