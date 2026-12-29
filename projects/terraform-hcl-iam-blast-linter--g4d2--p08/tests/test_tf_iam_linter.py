import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from tf_iam_linter import lint_hcl


class TestTfIamLinterV2(unittest.TestCase):
    def test_comments_braces_in_strings_deny_and_not_actions(self):
        hcl = """
data "aws_iam_policy_document" "commented" {
  # actions = ["*"]
  # resources = ["*"]
  statement {
    effect = "Deny"
    actions = ["*"]
    resources = ["*"]
  }
}
resource "aws_iam_policy" "brace_trap" {
  description = "has closing brace }"
  policy = jsonencode({ Statement = [{ Effect = "Allow", NotAction = "s3:GetObject", Resource = "*" }] })
}
"""
        findings = lint_hcl(hcl, "main.tf")
        by_res = {(f["resource"], f["rule"]) for f in findings}
        self.assertNotIn(("data.aws_iam_policy_document.commented", "TF-IAM-WILDCARD-ACTION"), by_res)
        self.assertIn(("resource.aws_iam_policy.brace_trap", "TF-IAM-NOT-ACTION"), by_res)
        self.assertIn(("resource.aws_iam_policy.brace_trap", "TF-IAM-WILDCARD-RESOURCE"), by_res)


if __name__ == "__main__":
    unittest.main()
