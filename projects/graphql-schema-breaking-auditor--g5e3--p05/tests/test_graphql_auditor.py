import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from graphql_auditor import diff_schemas


class TestGraphQLAuditorV2(unittest.TestCase):
    def test_block_string_hash_and_extend_type_merge(self):
        old = 'type A { """\n# Heading """\nid: ID! }\nextend type A { secret: String! }'
        new = 'type A { id: ID! }'
        ids = {f.rule_id for f in diff_schemas(old, new)}
        self.assertIn("GQL004", ids)  # A.secret removed

    def test_covariant_list_output_is_safe(self):
        old = "type Query { items: [String]! }"
        new = "type Query { items: [String!]! }"
        self.assertEqual([f for f in diff_schemas(old, new) if f.severity == "BREAKING"], [])

    def test_union_removal_and_independent_default_change(self):
        old = "union Search = User | Post\ninput F { n: Int = 5 }"
        new = "union Search = User\ninput F { n: Int! = 10, req: String! }"
        ids = {f.rule_id for f in diff_schemas(old, new)}
        self.assertIn("GQL012", ids)
        self.assertIn("GQL102", ids)
        self.assertIn("GQL011", ids)


if __name__ == "__main__":
    unittest.main()
