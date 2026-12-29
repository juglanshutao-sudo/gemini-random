import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from graphql_auditor import diff_schemas


class TestGraphQLAuditor(unittest.TestCase):
    def test_detects_breaking_and_dangerous_independently(self):
        old = """
        enum Role { ADMIN USER }
        input Filter { limit: Int = 10 }
        type Query {
          user(id: ID!, limit: Int = 20): String!
        }
        """
        new = """
        enum Role { ADMIN GUEST }
        input Filter { limit: Int! = 25, tenant: String! }
        type Query {
          user(id: ID!, limit: Int = 50, region: String!): String
        }
        """
        findings = diff_schemas(old, new)
        ids = {f.rule_id for f in findings}
        self.assertIn("GQL003", ids)  # removed enum USER
        self.assertIn("GQL101", ids)  # added enum GUEST
        self.assertIn("GQL102", ids)  # input default changed alongside type change
        self.assertIn("GQL011", ids)  # new required input field tenant
        self.assertIn("GQL007", ids)  # output field became nullable
        self.assertIn("GQL010", ids)  # new required arg region
        self.assertIn("GQL103", ids)  # arg default changed

    def test_safe_addition_zero_breaking(self):
        old = "type User { id: ID! }"
        new = "type User { id: ID!, email: String }"
        findings = diff_schemas(old, new)
        self.assertEqual([f for f in findings if f.severity == "BREAKING"], [])


if __name__ == "__main__":
    unittest.main()
