import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from sql_lock_linter import lint_sql


class TestSQLLockLinterV2(unittest.TestCase):
    def test_commented_timeout_tagged_dollar_and_multi_action_alter(self):
        sql = """
/* SET lock_timeout = '3s'; */
SET lock_timeout = '0';
ALTER TABLE users ADD COLUMN a text DEFAULT 'x', ADD COLUMN b int NOT NULL;
ALTER TABLE orders ADD CONSTRAINT fk_1 FOREIGN KEY (u) REFERENCES users(id), ADD CONSTRAINT c_1 CHECK (x > 0) NOT VALID;
DO $body$
BEGIN
  CREATE INDEX CONCURRENTLY idx_tagged ON users(email);
END $body$;
"""
        rules = {f.rule_id for f in lint_sql(sql)}
        self.assertTrue({"SQL006", "SQL003", "SQL005", "SQL001T"}.issubset(rules))

    def test_safe_migration_passes(self):
        sql = """
SET lock_timeout = '3s';
CREATE INDEX CONCURRENTLY idx_users_email ON users(email);
ALTER TABLE orders ADD CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id) NOT VALID;
"""
        self.assertEqual(lint_sql(sql), [])


if __name__ == "__main__":
    unittest.main()
