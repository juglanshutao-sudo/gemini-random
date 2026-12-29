import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from proto_auditor import diff_protos


class TestProtoAuditor(unittest.TestCase):
    def test_detects_wire_breaks_and_missing_reserved(self):
        old = """
        syntax = "proto3";
        package acme.v1;
        message Order {
          int32 id = 1;
          string sku = 2;
          int32 qty = 3;
        }
        """
        new = """
        syntax = "proto3";
        package acme.v1;
        message Order {
          sint32 id = 1;
          string item_sku = 2;
        }
        """
        ids = {f.rule_id for f in diff_protos(old, new)}
        self.assertIn("PB005", ids)  # int32 -> sint32 wire break
        self.assertIn("PB007", ids)  # sku -> item_sku JSON break
        self.assertIn("PB003", ids)  # tag 3 unreserved
        self.assertIn("PB004", ids)  # name qty unreserved

    def test_properly_reserved_deletion_passes(self):
        old = "package a; message M { int32 x = 1; int32 y = 2; }"
        new = 'package a; message M { int32 x = 1; reserved 2; reserved "y"; }'
        self.assertEqual(diff_protos(old, new), [])


if __name__ == "__main__":
    unittest.main()
