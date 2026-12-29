import unittest
from sqlguard import lint_sql


class TestSQLGuard(unittest.TestCase):
    def test_detects_unsafe_migration_patterns(self):
        sql = """
        -- Migration 0042
        ALTER TABLE users ADD COLUMN role TEXT NOT NULL;
        CREATE INDEX idx_users_email ON users(email);
        DELETE FROM sessions;
        TRUNCATE TABLE audit_logs;
        """
        rep = lint_sql(sql)
        self.assertEqual(rep["status"], "FAIL")
        rules = {f["rule_id"] for f in rep["findings"]}
        self.assertIn("ADD_NOT_NULL_NO_DEFAULT", rules)
        self.assertIn("INDEX_NOT_CONCURRENT", rules)
        self.assertIn("UNBOUNDED_DELETE", rules)
        self.assertIn("TRUNCATE_TABLE", rules)

    def test_quote_aware_semicolon_and_multi_action_alter(self):
        safe_quote = "UPDATE t SET msg = 'a;b -- not comment' WHERE id = 1;"
        self.assertEqual(lint_sql(safe_quote)["status"], "PASS")

        multi_alter = "ALTER TABLE u ADD COLUMN a INT NOT NULL, ADD COLUMN b INT DEFAULT 1;"
        rep = lint_sql(multi_alter)
        self.assertEqual(rep["status"], "FAIL")
        self.assertIn("ADD_NOT_NULL_NO_DEFAULT", {f["rule_id"] for f in rep["findings"]})

        del_alias = "DELETE FROM ONLY public.users u;"
        self.assertIn("UNBOUNDED_DELETE", {f["rule_id"] for f in lint_sql(del_alias)["findings"]})

    def test_allows_safe_concurrent_and_mysql_dialect(self):
        sql = """
        /* safe migration */
        ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'member';
        CREATE INDEX CONCURRENTLY idx_users_email ON users(email);
        DELETE FROM sessions WHERE expired_at < NOW();
        """
        rep = lint_sql(sql)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["finding_count"], 0)

        mysql_sql = "CREATE INDEX idx_users_email ON users(email);"
        self.assertEqual(lint_sql(mysql_sql, dialect="mysql")["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
