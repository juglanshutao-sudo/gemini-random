#!/usr/bin/env python3
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import chronicle_sql


class TestChronicleSQL(unittest.TestCase):
    def test_12_step_table_rebuild_migration_preserves_data(self):
        with tempfile.TemporaryDirectory() as td:
            db1 = os.path.join(td, "v1.db")
            db2 = os.path.join(td, "v2.db")
            c1 = sqlite3.connect(db1)
            c1.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, email TEXT, legacy TEXT)")
            c1.execute("INSERT INTO orders VALUES (1, 'a@b.com', 'dropme'), (2, 'c@d.com', 'old')")
            c1.commit()
            c1.close()

            c2 = sqlite3.connect(db2)
            c2.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
            c2.execute("CREATE INDEX idx_orders_email ON orders(email)")
            c2.commit()
            c2.close()

            mig = chronicle_sql.synthesize_migration(db1, db2)
            self.assertIn("__chronicle_new_orders", mig["sql"])
            # Actually apply migration to db1 and verify data preserved!
            c1 = sqlite3.connect(db1)
            c1.executescript(mig["sql"])
            rows = c1.execute("SELECT id, email FROM orders ORDER BY id").fetchall()
            c1.close()
            self.assertEqual(rows, [(1, "a@b.com"), (2, "c@d.com")])

    def test_query_profiler_and_index_advisor(self):
        with tempfile.TemporaryDirectory() as td:
            db = os.path.join(td, "app.db")
            c = sqlite3.connect(db)
            c.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT)")
            c.executemany("INSERT INTO events (user_id, kind) VALUES (?, ?)", [(i % 50, "click") for i in range(500)])
            c.commit()
            c.close()

            prof1 = chronicle_sql.profile_query(db, "SELECT * FROM events WHERE user_id = 7 AND kind = 'click'")
            self.assertIn("events", prof1["full_table_scans"])
            self.assertEqual(len(prof1["index_suggestions"]), 1)

            # Apply suggested index and verify full table scan disappears!
            c = sqlite3.connect(db)
            c.execute(prof1["index_suggestions"][0]["recommended_sql"])
            c.commit()
            c.close()
            prof2 = chronicle_sql.profile_query(db, "SELECT * FROM events WHERE user_id = 7 AND kind = 'click'")
            self.assertEqual(prof2["full_table_scans"], [])


if __name__ == "__main__":
    unittest.main()
