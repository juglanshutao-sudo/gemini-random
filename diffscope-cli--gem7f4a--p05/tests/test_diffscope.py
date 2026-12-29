#!/usr/bin/env python3
import csv
import json
import os
import sqlite3
import tempfile
import unittest
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import diffscope


class TestDiffScope(unittest.TestCase):
    def test_json_rename_and_type_change(self):
        old = {"user_name": "alice", "age": 30, "active": True, "score": 10}
        new = {"username": "alice", "age": "30", "active": True, "score": 10.5, "tier": "pro"}
        changes = diffscope.diff_json(old, new)
        kinds = {c.kind for c in changes}
        self.assertIn("renamed", kinds)
        self.assertIn("type_changed", kinds)
        self.assertIn("added", kinds)
        # age: int -> str is breaking; score: int -> float is warning
        age_c = [c for c in changes if c.path == "$.age"][0]
        score_c = [c for c in changes if c.path == "$.score"][0]
        self.assertEqual(age_c.severity, "breaking")
        self.assertEqual(score_c.severity, "warning")

    def test_openapi_breaking_rules(self):
        old = {
            "openapi": "3.0.3",
            "components": {
                "schemas": {
                    "Order": {
                        "type": "object",
                        "required": ["id"],
                        "properties": {
                            "id": {"type": "string"},
                            "status": {"type": "string", "enum": ["open", "paid", "closed"]},
                        },
                    }
                }
            },
        }
        new = {
            "openapi": "3.0.3",
            "components": {
                "schemas": {
                    "Order": {
                        "type": "object",
                        "required": ["id", "currency"],
                        "properties": {
                            "id": {"type": "integer"},
                            "currency": {"type": "string"},
                            "status": {"type": "string", "enum": ["open", "paid", "refunded"]},
                        },
                    }
                }
            },
        }
        changes = diffscope.diff_json(old, new, is_openapi=True)
        breaking = [c for c in changes if c.severity == "breaking"]
        # required currency added + id type changed + enum 'closed' removed => 3 breaking
        self.assertGreaterEqual(len(breaking), 3)

    def test_csv_diff(self):
        with tempfile.TemporaryDirectory() as td:
            f1 = os.path.join(td, "v1.csv")
            f2 = os.path.join(td, "v2.csv")
            with open(f1, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["id", "price", "legacy"])
                w.writerow(["1", "10", "x"])
                w.writerow(["2", "20", "y"])
            with open(f2, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["id", "price", "currency"])
                w.writerow(["1", "12", "USD"])
                w.writerow(["3", "30", "USD"])
            changes = diffscope.diff_csv(f1, f2, key_col="id")
            self.assertTrue(any(c.path == "column:legacy" and c.severity == "breaking" for c in changes))
            self.assertTrue(any(c.path == "row[id=1].price" and c.kind == "modified" for c in changes))
            self.assertTrue(any(c.path == "row[id=2]" and c.kind == "removed" for c in changes))
            self.assertTrue(any(c.path == "row[id=3]" and c.kind == "added" for c in changes))

    def test_sqlite_schema_diff_and_cli(self):
        with tempfile.TemporaryDirectory() as td:
            db1 = os.path.join(td, "v1.db")
            db2 = os.path.join(td, "v2.db")
            c1 = sqlite3.connect(db1)
            c1.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, age INTEGER)")
            c1.commit()
            c1.close()

            c2 = sqlite3.connect(db2)
            c2.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, score REAL NOT NULL)")
            c2.execute("CREATE INDEX idx_users_email ON users(email)")
            c2.commit()
            c2.close()

            html_out = os.path.join(td, "report.html")
            json_out = os.path.join(td, "report.json")
            rc = diffscope.main([db1, db2, "--fail-on-breaking", "--html-out", html_out, "--json-out", json_out])
            self.assertEqual(rc, 2)
            self.assertTrue(os.path.exists(html_out))
            with open(json_out) as f:
                rep = json.load(f)
            self.assertGreaterEqual(rep["counts"]["breaking"], 3)



    def test_v2_regression_edge_cases(self):
        # 1. Unrelated booleans must NOT be flagged as renamed
        ch = diffscope.diff_json({"is_admin": True}, {"is_active": True})
        self.assertFalse(any(c.kind == "renamed" for c in ch))
        # 2. OpenAPI parameter required: false -> true is breaking
        old_api = {"paths": {"/x": {"get": {"parameters": [{"in": "query", "name": "q", "required": False}]}}}}
        new_api = {"paths": {"/x": {"get": {"parameters": [{"in": "query", "name": "q", "required": True}]}}}}
        ch2 = diffscope.diff_json(old_api, new_api, is_openapi=True)
        self.assertTrue(any(c.severity == "breaking" for c in ch2))
        # 3. Header-only CSV preserves columns
        with tempfile.TemporaryDirectory() as td:
            f1, f2 = os.path.join(td, "a.csv"), os.path.join(td, "b.csv")
            with open(f1, "w") as f: f.write("id,name\n")
            with open(f2, "w") as f: f.write("id,name\n1,Alice\n")
            ch3 = diffscope.diff_csv(f1, f2)
            self.assertFalse(any(c.path.startswith("column:") for c in ch3))
            self.assertTrue(any(c.kind == "added" and "row[id=1]" in c.path for c in ch3))
        # 4. HTML truncation does not split entities
        rep = diffscope.render_html_report("a.json", "b.json", "json", [diffscope.Change("$.s", "modified", "info", '"' * 150, "ok", "test")])
        self.assertNotIn("&qu<", rep)

if __name__ == "__main__":
    unittest.main()
