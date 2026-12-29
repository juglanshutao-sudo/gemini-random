import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from proto_auditor import diff_protos, parse_proto


class TestProtoAuditorV2(unittest.TestCase):
    def test_oneof_nested_fields_and_reserved_to_max(self):
        old = "package a; message M { oneof p { string card = 1; } int64 total = 10; int32 x = 2; }"
        new = 'package a; message M { oneof p { string card = 1; } reserved 10 to max; reserved "total"; uint32 x = 2; }'
        ids = {f.rule_id for f in diff_protos(old, new)}
        self.assertNotIn("PB003", ids)  # 10 to max covers tag 10
        self.assertIn("PB005", ids)     # int32 -> uint32 signedness flip

    def test_non_zero_enum_rename_and_single_line_parse(self):
        p = parse_proto("package a; message M { int32 x = 1; int32 y = 2; }")
        self.assertEqual(set(p["messages"]["M"]["fields"].keys()), {1, 2})
        old = "enum S { UNSPEC = 0; ACTIVE = 1; }"
        new = "enum S { UNSPEC = 0; ENABLED = 1; }"
        ids = {f.rule_id for f in diff_protos(old, new)}
        self.assertIn("PB010", ids)


if __name__ == "__main__":
    unittest.main()
