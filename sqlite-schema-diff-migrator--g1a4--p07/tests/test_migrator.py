import unittest, tempfile, pathlib, sqlite3, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from sqlite_migrator import introspect_db, load_ddl_to_mem, generate_migration, dry_run_verify

class TestSqliteMigrator(unittest.TestCase):
    def test_parent_rebuild_preserves_cascade_children(self):
        """Regression test for drizzle-orm#5782: rebuilding a parent table with ON DELETE CASCADE children MUST NOT wipe child rows."""
        with tempfile.TemporaryDirectory() as td:
            db = pathlib.Path(td) / "app.sqlite"
            conn = sqlite3.connect(str(db))
            conn.execute("PRAGMA foreign_keys = ON")
            conn.executescript("""
                CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
                CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, amount REAL);
                INSERT INTO users VALUES (1, 'Alice'), (2, 'Bob');
                INSERT INTO orders VALUES (10, 1, 99.5), (11, 1, 42.0), (12, 2, 15.0);
            """)
            conn.commit()
            old_s = introspect_db(conn)
            conn.close()

            target_sql = """
                CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT DEFAULT 'unknown@example.com');
                CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, amount REAL);
                CREATE INDEX idx_orders_user ON orders(user_id);
            """
            new_s = introspect_db(load_ddl_to_mem(target_sql))
            script, plan = generate_migration(old_s, new_s)
            self.assertIn("users", plan["rebuild_tables"])
            dry = dry_run_verify(db, script)
            self.assertTrue(dry["ok"])
            self.assertEqual(dry["after_counts"]["users"], 2)
            self.assertEqual(dry["after_counts"]["orders"], 3)  # Zero cascade data loss!

if __name__ == "__main__":
    unittest.main()

    def test_v2_trigger_preservation_and_wal(self):
        import sqlite3, tempfile, pathlib
        with tempfile.TemporaryDirectory() as td:
            db = pathlib.Path(td) / "wal.db"
            c = sqlite3.connect(str(db))
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript("""
                CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT);
                CREATE TABLE audit (msg TEXT);
                CREATE TRIGGER trg_items AFTER INSERT ON items BEGIN INSERT INTO audit VALUES (NEW.name); END;
                INSERT INTO items VALUES (1, 'alpha');
            """)
            c.commit(); c.close()
            old_s = migrator.introspect_db(sqlite3.connect(str(db)))
            new_c = migrator.load_ddl_to_mem("""
                CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, name TEXT, qty INTEGER DEFAULT 0);
                CREATE TABLE audit (msg TEXT);
                CREATE TRIGGER trg_items AFTER INSERT ON items BEGIN INSERT INTO audit VALUES (NEW.name); END;
            """)
            stmts, _ = migrator.generate_migration(old_s, migrator.introspect_db(new_c))
            self.assertTrue(any("CREATE TRIGGER trg_items" in s for s in stmts))
            res = migrator.dry_run_verify(db, stmts)
            self.assertTrue(res["ok"])
            self.assertEqual(res["after_counts"]["items"], 1)
